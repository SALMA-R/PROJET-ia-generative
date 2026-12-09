"""Interface V1 ; aucun accès direct à Qdrant, aux modèles ou aux fichiers privés."""

import json
import os
from hashlib import sha256

import httpx
import streamlit as st

st.set_page_config(page_title="MaintiDoc", page_icon="📘", layout="wide")
st.title("MaintiDoc")
st.caption("Assistant documentaire de maintenance · V1 textuelle · Sources vérifiables")


def request(method, path, **kwargs):
    with httpx.Client(base_url=api, timeout=600, trust_env=False) as client:
        response = client.request(
            method, path, headers={"Authorization": f"Bearer {token}"}, **kwargs
        )
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", "Requête refusée")
        except ValueError:
            detail = "Réponse inattendue du serveur"
        raise RuntimeError(f"{response.status_code} · {detail}")
    return response


with st.sidebar:
    st.header("Connexion locale")
    api = st.text_input(
        "API FastAPI", value=os.getenv("MAINTIDOC_API_URL", "http://127.0.0.1:8000")
    )
    token = st.text_input("Jeton personnel de démonstration", type="password")
    st.caption("Les droits sont vérifiés par l'API. Ne partagez pas votre jeton.")

identity = sha256(f"{api}:{token}".encode()).hexdigest()
if st.session_state.get("identity") != identity:
    st.session_state.pop("last_answer", None)
    st.session_state["identity"] = identity

try:
    status = request("GET", "/health").json()
    current_profile = (status.get("profile", "academic"), status.get("embedding_model"))
    if st.session_state.get("response_profile") != current_profile:
        st.session_state.pop("last_answer", None)
        st.session_state["response_profile"] = current_profile
    st.caption(
        "Profil actif : "
        + status.get("profile", "academic")
        + " · "
        + status.get("embedding_model", "BAAI/bge-m3")
    )
    if status["status"] == "degraded":
        st.warning(
            "Services à préparer : "
            + ", ".join(
                f"{k} : {v}"
                for k, v in status["services"].items()
                if v not in {"ok", "cached", "configured"}
            )
        )
except (httpx.HTTPError, RuntimeError, ValueError):
    st.error("API indisponible. Lancez FastAPI et vérifiez son adresse.")
    st.stop()
if not token:
    st.info("Saisissez votre jeton pour accéder aux documents autorisés.")
    st.stop()
try:
    user = request("GET", "/me").json()
except (httpx.HTTPError, RuntimeError, ValueError) as exc:
    st.error(str(exc))
    st.stop()

st.sidebar.success(f"{user['name']} · {', '.join(user['groups'])}")
questions, documents = st.tabs(["Poser une question", "Documents autorisés"])
with questions:
    with st.form("question"):
        question = st.text_area(
            "Votre question", placeholder="Quelle pression prévoit le manuel de la pompe P-100 ?"
        )
        submit = st.form_submit_button("Rechercher une réponse", type="primary")
    if submit:
        st.session_state.pop("last_answer", None)
        try:
            with st.spinner("Recherche documentaire et vérification des preuves…"):
                answer = request("POST", "/ask", json={"question": question}).json()
            st.session_state["last_answer"] = answer
        except (httpx.HTTPError, RuntimeError, ValueError) as exc:
            st.error(str(exc))
    if "last_answer" in st.session_state:
        answer = st.session_state["last_answer"]
        if answer.get("mode") == "generative":
            st.caption("Réponse rédigée par Ollama local · citations contrôlées")
        elif answer.get("mode") == "extractive":
            st.caption("Mode extractif : passages sélectionnés, sans synthèse générative")
        st.text(answer["answer"])
        for source in answer["sources"]:
            with st.expander(
                f"[{source['number']}] {source['document']} · "
                f"v{source['version']} · page {source['page']}"
            ):
                st.text(source["quote"])
                st.caption(f"Passage : {source['passage_id']}")
                if st.button("Obtenir le PDF", key=f"last-{source['number']}"):
                    try:
                        pdf = request("GET", source["url"].split("#")[0])
                        st.download_button(
                            "Télécharger le PDF",
                            pdf.content,
                            file_name=source["document"],
                            mime="application/pdf",
                            key=f"download-{source['number']}",
                        )
                    except (httpx.HTTPError, RuntimeError) as exc:
                        st.error(str(exc))

with documents:
    if st.button("Actualiser la liste"):
        try:
            docs = request("GET", "/documents").json()
            st.dataframe(docs, use_container_width=True) if docs else st.info(
                "Aucun document autorisé indexé."
            )
        except (httpx.HTTPError, RuntimeError, ValueError) as exc:
            st.error(str(exc))
    if user["can_ingest"]:
        st.subheader("Ajouter un PDF")
        with st.form("upload"):
            pdf = st.file_uploader("Document technique PDF (maximum 20 Mio)", type=["pdf"])
            version = st.text_input("Version", "1.0")
            family = st.text_input("Famille d'équipement", "pompes")
            groups = st.multiselect("Groupes autorisés", user["groups"], default=user["groups"])
            synthetic = st.checkbox("Document synthétique de démonstration")
            upload = st.form_submit_button("Indexer le PDF")
        if upload and pdf:
            try:
                metadata = {
                    "name": pdf.name,
                    "version": version,
                    "equipment_family": family,
                    "allowed_groups": groups,
                    "synthetic": synthetic,
                }
                with st.spinner("Extraction et indexation…"):
                    result = request(
                        "POST",
                        "/documents/ingest",
                        data={"metadata": json.dumps(metadata)},
                        files={"file": (pdf.name, pdf.getvalue(), "application/pdf")},
                    ).json()
                st.success(
                    f"{result['passages']} passages indexés. Identifiant : {result['document_id']}"
                )
                for warning in result["warnings"]:
                    st.warning(warning)
            except (httpx.HTTPError, RuntimeError, ValueError) as exc:
                st.error(str(exc))
    else:
        st.caption("Votre compte permet la consultation ; l'ingestion nécessite un droit dédié.")

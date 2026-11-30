"""Interface image optionnelle : HTTP uniquement, aucun modèle ou accès disque privé."""

import json
import os
from hashlib import sha256

import httpx
import streamlit as st

st.set_page_config(page_title="MaintiDoc — Analyse d'images", page_icon="📷", layout="wide")
st.title("MaintiDoc — Analyse d'images")
st.caption("Module phase 2 optionnel · aucune analyse réelle validée pour le moment")
api = st.sidebar.text_input(
    "API du module image", os.getenv("MAINTIDOC_IMAGE_API_URL", "http://127.0.0.1:8001")
)
token = st.sidebar.text_input("Jeton personnel", type="password")
identity = sha256(f"{api}:{token}".encode()).hexdigest()
if st.session_state.get("image_identity") != identity:
    st.session_state.pop("image_result", None)
    st.session_state["image_identity"] = identity


def request(method, path, **kwargs):
    if not path.startswith("/") or path.startswith("//") or "\\" in path or "://" in path:
        raise RuntimeError("Chemin de source non autorisé.")
    with httpx.Client(base_url=api, timeout=600, trust_env=False) as client:
        response = client.request(
            method, path, headers={"Authorization": f"Bearer {token}"}, **kwargs
        )
    if response.status_code >= 400:
        try:
            message = response.json().get("detail", "Requête refusée.")
        except ValueError:
            message = "Réponse inattendue du serveur."
        raise RuntimeError(f"{response.status_code} · {message}")
    if response.headers.get("content-type", "").split(";")[0] in {"image/png", "application/pdf"}:
        return response.content
    return response.json()


if not token:
    st.info("Saisissez votre jeton. Les photos sont privées et les documents filtrés côté serveur.")
    st.stop()
try:
    capability = request("GET", "/multimodal/capabilities")
    access = (
        tuple(capability.get("groups", [])),
        capability["execution_mode"],
        capability["model_id"],
        capability.get("visual_search_enabled", False),
    )
    if st.session_state.get("image_access") != access:
        st.session_state.pop("image_result", None)
        st.session_state["image_access"] = access
    st.caption(f"Modèle prévu : {capability['model_id']} · mode : {capability['execution_mode']}")
    if capability["execution_mode"] == "disabled":
        st.warning("VLM désactivé : préparation des photos disponible, aucune analyse IA réelle.")
    elif capability["execution_mode"] == "simulated":
        st.warning("MODE SIMULÉ — aucune validation d'un modèle réel.")
    if not capability.get("visual_search_enabled", False):
        st.caption("Recherche CLIP désactivée : le contexte documentaire reste textuel.")
except (httpx.HTTPError, RuntimeError, ValueError, KeyError):
    st.error("Module image indisponible. Vérifiez l'adresse et le jeton.")
    st.stop()

with st.form("image-analysis"):
    photo = st.file_uploader(
        "Photographie JPEG ou PNG · maximum 8 Mio", type=["jpg", "jpeg", "png"]
    )
    question = st.text_area(
        "Question", placeholder="Quels éléments documentés dois-je vérifier sur cet équipement ?"
    )
    submitted = st.form_submit_button("Préparer et analyser")

if submitted:
    st.session_state.pop("image_result", None)
    if photo is None:
        st.error("Sélectionnez une photographie.")
    elif not 3 <= len(question.strip()) <= 2000:
        st.error("Posez une question de 3 à 2000 caractères.")
    elif len(photo.getvalue()) > 8 * 1024 * 1024:
        st.error("La photographie dépasse 8 Mio.")
    else:
        try:
            with st.spinner("Préparation et contrôle des sources…"):
                receipt = request(
                    "POST",
                    "/multimodal/photos",
                    files={"file": (photo.name, photo.getvalue(), photo.type)},
                )
                result = request(
                    "POST",
                    "/multimodal/analyze",
                    json={"photo_id": receipt["photo_id"], "question": question},
                )
            st.session_state["image_result"] = result
        except (httpx.HTTPError, RuntimeError, ValueError, KeyError) as exc:
            st.error(str(exc))

if "image_result" in st.session_state:
    result = st.session_state["image_result"]
    st.caption(f"Dernière analyse · exécution : {result['execution_mode']}")
    answer = result["analysis"]
    st.text(answer["answer"])
    if answer.get("clarification"):
        st.info(answer["clarification"]["question"])
    for observation in answer["observations"]:
        st.text("Observation du modèle : " + observation["description"])
        st.caption("Confiance qualitative, non calibrée : " + observation["certainty"])
    for uncertainty in answer["uncertainties"]:
        st.warning(uncertainty["explanation"])
    for citation in answer["citations"]:
        with st.expander(
            f"[{citation['number']}] {citation['document']} · "
            f"v{citation['version']} · page {citation['page']}"
        ):
            st.text(citation.get("quote") or "Figure : " + str(citation.get("figure_id")))
            try:
                if citation.get("source_url") and st.button(
                    "Ouvrir la source", key=f"source-{citation['number']}"
                ):
                    content = request("GET", citation["source_url"].split("#")[0])
                    if citation["modality"] == "image":
                        st.image(
                            content,
                            caption=f"Figure {citation.get('figure_id')} · page {citation['page']}",
                        )
                    else:
                        st.download_button(
                            "Télécharger le PDF",
                            content,
                            file_name=citation["document"],
                            mime="application/pdf",
                            on_click="ignore",
                        )
                if citation.get("pdf_url") and st.button(
                    "Obtenir le PDF original", key=f"pdf-{citation['number']}"
                ):
                    content = request("GET", citation["pdf_url"])
                    st.download_button(
                        "Télécharger l'original",
                        content,
                        file_name=citation["document"],
                        mime="application/pdf",
                        on_click="ignore",
                    )
            except (httpx.HTTPError, RuntimeError) as exc:
                st.error(str(exc))

with st.expander("Préparer les illustrations d'un PDF autorisé"), st.container():
    st.caption("Le texte du PDF s'indexe dans l'interface V1. Cette zone prépare ses figures.")
    if not capability.get("can_ingest", False):
        st.caption("L'ajout documentaire nécessite un droit d'ingestion.")
        st.stop()
    with st.form("visual-document"):
        document = st.file_uploader("PDF illustré · maximum 20 Mio", type=["pdf"])
        version = st.text_input("Version du PDF", "1.0")
        family = st.text_input("Famille d'équipement", "pompes")
        groups = st.multiselect(
            "Groupes autorisés", capability.get("groups", []), default=capability.get("groups", [])
        )
        synthetic = st.checkbox("Document synthétique de démonstration", False)
        index_visual = st.checkbox(
            "Indexer les figures avec CLIP",
            False,
            disabled=not capability.get("visual_search_enabled", False),
        )
        upload_document = st.form_submit_button("Préparer les figures")
    if upload_document and document:
        try:
            metadata = {
                "name": document.name,
                "version": version,
                "equipment_family": family,
                "allowed_groups": groups,
                "synthetic": synthetic,
            }
            result = request(
                "POST",
                "/multimodal/documents",
                data={"metadata": json.dumps(metadata), "index_visual": str(index_visual).lower()},
                files={"file": (document.name, document.getvalue(), "application/pdf")},
            )
            st.success(
                f"{result['visuals']} visuels préparés ; {result['indexed']} indexés. "
                f"État : {result['state']}."
            )
            for warning in result["warnings"]:
                st.warning(warning)
        except (httpx.HTTPError, RuntimeError, ValueError, KeyError) as exc:
            st.error(str(exc))

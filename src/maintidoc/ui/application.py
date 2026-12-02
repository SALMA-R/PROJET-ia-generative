"""Point de composition du tableau de bord MaintiDoc, sans chargement de modèle."""

import json
import os
from hashlib import sha256
from pathlib import Path

import streamlit as st

from maintidoc.ui.client import APIClient, APIError
from maintidoc.ui.pages import PAGES, RENDERERS
from maintidoc.ui.theme import inject_css


def clear_private_state():
    for key in list(st.session_state):
        if key.startswith("md_private_") or key == "md_sources":
            del st.session_state[key]


def main():
    st.set_page_config(
        page_title="MaintiDoc · Maintenance documentaire", page_icon="🔧", layout="wide"
    )
    st.markdown(inject_css(), unsafe_allow_html=True)
    credentials = {}
    demo = os.getenv("MAINTIDOC_UI_DEMO_LOGIN", "false").lower() == "true"
    if demo:
        try:
            data = json.loads(
                Path("artifacts/demo-credentials.json").read_text(encoding="utf-8-sig")
            )
            credentials = {k: v for k, v in data.items() if isinstance(v, str)}
        except (OSError, ValueError, AttributeError):
            pass
    with st.sidebar:
        st.markdown(
            '<div class="md-brand"><span class="md-monogram">MD</span>'
            "<div><strong>MaintiDoc</strong><small>Espace de maintenance</small></div></div>",
            unsafe_allow_html=True,
        )
        with st.expander("Connexion", expanded=not bool(st.session_state.get("md_token"))):
            api = st.text_input(
                "Adresse de l'API",
                value=os.getenv("MAINTIDOC_APP_API_URL", "http://127.0.0.1:8003"),
                key="md_api",
            )
            if credentials:

                def select_identity():
                    st.session_state.md_token = credentials.get(st.session_state.md_demo_role, "")
                    clear_private_state()

                st.selectbox(
                    "Compte de démonstration",
                    ["Saisie manuelle"] + list(credentials),
                    key="md_demo_role",
                    on_change=select_identity,
                )
                st.caption("Mode local explicite · les permissions restent vérifiées par FastAPI.")
            token = st.text_input("Jeton personnel", type="password", key="md_token").strip()
        st.caption("Assistant documentaire multimodal et agentique")
    identity = sha256(f"{api}:{token}".encode()).hexdigest()
    if st.session_state.get("md_identity") != identity:
        clear_private_state()
        st.session_state.md_identity = identity
    if not token:
        st.caption("DOCUMENTATION • MAINTENANCE • DÉCISIONS CONTRÔLÉES")
        st.title("La bonne information,\nau bon moment.")
        st.write(
            "MaintiDoc réunit vos manuels, les preuves documentaires et "
            "les demandes de maintenance dans un espace sécurisé."
        )
        st.info("Connectez-vous dans la barre latérale avec votre jeton personnel.")
        cols = st.columns(3)
        for column, title, body in zip(
            cols,
            ["Interroger", "Vérifier", "Décider"],
            [
                "Retrouver les passages utiles dans les documents autorisés.",
                "Consulter les pages et figures citées, avec leurs limites.",
                "Approuver explicitement chaque création de ticket.",
            ],
            strict=True,
        ):
            with column, st.container(border=True):
                st.subheader(title)
                st.write(body)
        return
    try:
        client = APIClient(api, token)
        user = client.get("/me")
    except APIError as exc:
        clear_private_state()
        st.error(str(exc))
        return
    permissions = (user["name"], tuple(sorted(user["groups"])), bool(user.get("can_ingest")))
    if st.session_state.get("md_permissions") != permissions:
        clear_private_state()
        st.session_state.md_permissions = permissions
    with st.sidebar:
        st.markdown("---")
        st.write("**" + user["name"] + "**")
        st.caption(" · ".join(user["groups"]))
        page = st.radio("Navigation", PAGES, key="md_page", label_visibility="collapsed")
        st.markdown("---")
        st.caption("Démonstration académique\nÉquipements fictifs uniquement")
    try:
        RENDERERS[page](client, user)
    except APIError as exc:
        st.error(str(exc))
        st.info("Vous pouvez continuer sur une autre page. Aucune réponse ni action n'est simulée.")

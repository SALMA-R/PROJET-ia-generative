"""Composition de l'interface ; connexion validée par FastAPI avant tout accès privé."""

import json
import os
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from maintidoc.ui.client import APIClient, APIError
from maintidoc.ui.design import wordmark
from maintidoc.ui.login import render_login
from maintidoc.ui.navigation import new_chat, render_navigation
from maintidoc.ui.pages import RENDERERS
from maintidoc.ui.theme import inject_css


def clear_private_state():
    for key in list(st.session_state):
        if key.startswith("md_private_") or key == "md_sources":
            del st.session_state[key]


def invalidate_login():
    clear_private_state()
    st.session_state.md_private_chat = []
    st.session_state.pop("md_authenticated_identity", None)
    st.session_state.pop("md_permissions", None)
    st.session_state.pop("md_login_error", None)


def logout():
    invalidate_login()
    st.session_state.md_token = ""
    st.session_state.md_demo_role = "Saisie manuelle"
    st.session_state.pop("md_identity", None)


def identity_key(api, token):
    return sha256(f"{api}:{token}".encode()).hexdigest()


def verified_user(api, token):
    try:
        _ = urlsplit(api).port  # Valide aussi les ports et les adresses IPv6 mal formées.
        client = APIClient(api, token)
    except ValueError:
        raise APIError("Adresse de l’API invalide. Vérifiez la configuration avancée.") from None
    user = client.get("/me")
    if (
        not isinstance(user, dict)
        or not isinstance(user.get("name"), str)
        or not user["name"]
        or not isinstance(user.get("groups"), list)
        or not user["groups"]
        or not all(isinstance(group, str) and group for group in user["groups"])
        or type(user.get("can_ingest", False)) is not bool
    ):
        raise APIError("Le service d'identité a renvoyé une réponse inattendue.")
    return client, user


def permissions(user):
    return user["name"], tuple(sorted(user["groups"])), user.get("can_ingest", False)


def submit_login(api, token):
    invalidate_login()
    if not token:
        return "Saisissez votre jeton d’accès ou sélectionnez un compte de démonstration."
    try:
        _, user = verified_user(api, token)
    except APIError as exc:
        message = (
            "Jeton d’accès invalide ou non autorisé. Vérifiez votre compte et réessayez."
            if exc.status in {401, 403}
            else str(exc)
        )
        st.session_state.md_login_error = message
        return message
    fingerprint = identity_key(api, token)
    st.session_state.md_authenticated_identity = fingerprint
    st.session_state.md_identity = fingerprint
    st.session_state.md_permissions = permissions(user)
    st.session_state.md_page = "Assistant IA"
    return None


def main():
    st.set_page_config(
        page_title="MaintiDoc · Maintenance documentaire",
        page_icon="🔧",
        layout="wide",
        initial_sidebar_state="auto",
    )
    st.markdown(inject_css(), unsafe_allow_html=True)
    credentials = {}
    if os.getenv("MAINTIDOC_UI_DEMO_LOGIN", "false").lower() == "true":
        try:
            data = json.loads(Path("artifacts/demo-credentials.json").read_text("utf-8-sig"))
            credentials = {k: v for k, v in data.items() if isinstance(v, str)}
        except (OSError, ValueError, AttributeError):
            pass

    def select_identity():
        st.session_state.md_token = credentials.get(st.session_state.md_demo_role, "")
        invalidate_login()

    api = st.session_state.get(
        "md_api", os.getenv("MAINTIDOC_APP_API_URL", "http://127.0.0.1:8003")
    ).strip()
    token = st.session_state.get("md_token", "").strip()
    fingerprint = identity_key(api, token)
    if not token or st.session_state.get("md_authenticated_identity") != fingerprint:
        render_login(credentials, select_identity, submit_login)
        return
    try:
        client, user = verified_user(api, token)
    except APIError as exc:
        invalidate_login()
        st.session_state.md_login_error = (
            "Votre session n’est plus autorisée. Connectez-vous à nouveau."
            if exc.status in {401, 403}
            else str(exc)
        )
        render_login(credentials, select_identity, submit_login)
        return
    if st.session_state.get("md_permissions") != permissions(user):
        clear_private_state()
        st.session_state.md_permissions = permissions(user)
    with st.sidebar:
        st.markdown(wordmark(), unsafe_allow_html=True)
        st.button(
            "Nouvelle conversation",
            icon=":material/add_comment:",
            on_click=new_chat,
            width="stretch",
            type="secondary",
        )
        render_navigation()
        st.divider()
        from maintidoc.ui.conversation import sidebar

        sidebar(client)
        st.divider()
        st.write("**" + user["name"] + "**")
        st.caption(" · ".join(user["groups"]))
        st.caption(
            "Importation autorisée" if user.get("can_ingest") else "Consultation documentaire"
        )
        st.button("Se déconnecter", icon=":material/logout:", on_click=logout, width="stretch")
        with st.expander("Changer de compte", expanded=False):
            if credentials:
                st.selectbox(
                    "Compte de démonstration",
                    ["Saisie manuelle", *credentials],
                    key="md_demo_role",
                    index=None,
                    on_change=select_identity,
                )
            st.text_input(
                "Jeton personnel", type="password", key="md_token", on_change=invalidate_login
            )
            with st.expander("Configuration avancée", expanded=False):
                st.text_input("Adresse de l'API", key="md_api", on_change=invalidate_login)
            st.caption("Le changement d’identité efface le contexte et nécessite une connexion.")
            st.button("Ouvrir la page de connexion", on_click=invalidate_login, width="stretch")
    page = st.session_state.get("md_page", "Assistant IA")
    try:
        RENDERERS.get(page, RENDERERS["Assistant IA"])(client, user)
    except APIError as exc:
        st.error(str(exc))
        st.info("Vous pouvez continuer sur une autre page. Aucune réponse ni action n'est simulée.")

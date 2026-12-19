"""Connexion plein écran : identité visuelle locale et vrais widgets authentifiés."""

import os
from base64 import b64encode
from pathlib import Path

import streamlit as st

from maintidoc.ui.design import LOGO

ASSETS = Path(__file__).parent / "assets"


def icon(paths):
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + paths + "</svg>"
    )


LOCK = icon(
    '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v2"/>'
)


def brand_html():
    image = b64encode((ASSETS / "login-industrial.svg").read_bytes()).decode("ascii")
    capabilities = [
        (
            icon(
                '<rect x="3" y="4" width="18" height="16" rx="3"/>'
                '<circle cx="8" cy="9" r="1.5"/><path d="m5 17 5-5 3 3 3-4 3 6"/>'
            ),
            "Analyse intelligente des photographies",
        ),
        (
            icon('<path d="M5 3h10l4 4v14H5zM14 3v5h5M8 12h8M8 16h5"/>'),
            "Recherche documentaire sourcée",
        ),
        (
            icon(
                '<circle cx="5" cy="12" r="2"/><circle cx="18" cy="5" r="2"/>'
                '<circle cx="18" cy="19" r="2"/><path d="m7 11 9-5M7 13l9 5"/>'
            ),
            "Orchestration agentique",
        ),
        (
            icon('<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6zM8 12l3 3 5-6"/>'),
            "Sécurité et validation humaine",
        ),
    ]
    features = "".join(
        f'<div class="md-login-capability">{picture}<span>{title}</span></div>'
        for picture, title in capabilities
    )
    return (
        '<section class="md-login-brand" aria-label="Présentation de MaintiDoc">'
        '<div class="md-login-wordmark"><span class="md-login-mark">'
        + LOGO
        + "</span>MaintiDoc</div><div>"
        '<p class="md-login-eyebrow">L’INTELLIGENCE AU SERVICE DU TERRAIN</p>'
        "<h1>La maintenance à l’ère de l’intelligence artificielle.</h1>"
        '<p class="md-login-tagline">'
        "Votre assistant documentaire multimodal et agentique.</p></div>"
        f'<img class="md-login-art" src="data:image/svg+xml;base64,{image}" '
        'alt="Illustration décorative originale : équipement industriel '
        'et documentation connectée."/>'
        f'<div class="md-login-capabilities">{features}</div>'
        '<div class="md-login-footer">MaintiDoc © 2026 — Projet IA générative.</div></section>'
    )


def render_login(credentials, select_account, submit):
    """submit vérifie FastAPI ; aucune autorité n'est accordée par le sélecteur."""
    st.markdown((ASSETS / "login.css").read_text("utf-8"), unsafe_allow_html=True)
    with st.container(key="login-shell"):
        left, right = st.columns([0.45, 0.55], gap=None)
        with left:
            st.markdown(brand_html(), unsafe_allow_html=True)
        with right, st.container(key="login-form-panel"), st.container(key="login-card"):
            st.markdown(
                '<div class="md-login-mobile-brand"><span class="md-login-mark">'
                + LOGO
                + "</span>MaintiDoc</div>"
                '<div class="md-login-intro">'
                '<p class="md-login-kicker">VOTRE ESPACE MAINTENANCE</p>'
                "<h2>Bienvenue !</h2><p>Connectez-vous à votre espace de travail.</p></div>",
                unsafe_allow_html=True,
            )
            if credentials:
                st.session_state.setdefault("md_demo_role", "Saisie manuelle")
                st.selectbox(
                    "Compte de démonstration",
                    ["Saisie manuelle", *credentials],
                    key="md_demo_role",
                    index=None,
                    on_change=select_account,
                )
            else:
                st.selectbox("Compte utilisateur", ["Compte personnel"], disabled=True)
            with st.form("md-login", border=False):
                token = st.text_input(
                    "Jeton personnel",
                    type="password",
                    key="md_token",
                    placeholder="Saisissez votre jeton d’accès",
                    help="Le jeton est personnel. Ne le partagez pas et ne le publiez pas.",
                )
                submitted = st.form_submit_button("Se connecter", type="primary", width="stretch")
            notice = st.empty()
            st.markdown(
                '<div class="md-login-secure">'
                + LOCK
                + "<span>Accès protégé · droits vérifiés côté serveur</span></div>",
                unsafe_allow_html=True,
            )
            with st.expander("Configuration avancée", expanded=False):
                st.session_state.setdefault(
                    "md_api", os.getenv("MAINTIDOC_APP_API_URL", "http://127.0.0.1:8003")
                )
                api = st.text_input("Adresse de l'API", key="md_api")
                st.caption(
                    "Configuration locale. Aucun jeton n’est transmis à une adresse externe."
                )
            st.markdown(
                '<p class="md-login-note">Démonstration académique · les fonctions IA dépendent '
                "des modèles disponibles.</p>",
                unsafe_allow_html=True,
            )
            if submitted:
                with st.spinner("Vérification de votre identité…"):
                    error = submit(api.strip(), token.strip())
                if error:
                    notice.error(error)
                else:
                    st.rerun()
            elif st.session_state.get("md_login_error"):
                notice.error(st.session_state.md_login_error)

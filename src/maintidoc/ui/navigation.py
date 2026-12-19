"""Navigation native accessible ; aucune radio ni destination donnée par un modèle."""

import streamlit as st

NAVIGATION = [
    ("Assistant IA", "Assistant IA", ":material/chat:"),
    ("Tableau de bord", "Tableau de bord", ":material/dashboard:"),
    ("Gestion documentaire", "Bibliothèque documentaire", ":material/library_books:"),
    ("Maintenance et tickets", "Maintenance et tickets", ":material/build_circle:"),
    ("Évaluation et performances", "Évaluation et performances", ":material/monitoring:"),
    ("Paramètres", "Paramètres", ":material/settings:"),
]


def go(page):
    st.session_state.md_page = page


def new_chat():
    from maintidoc.ui.conversation import new_conversation

    new_conversation()
    go("Assistant IA")


def render_navigation():
    with st.container(key="navigation"):
        for page, title, icon in NAVIGATION:
            st.button(
                title,
                key="nav-" + page,
                icon=icon,
                width="stretch",
                type="primary" if st.session_state.md_page == page else "tertiary",
                on_click=go,
                args=(page,),
            )

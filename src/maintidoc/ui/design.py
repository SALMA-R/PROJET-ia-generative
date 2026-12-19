"""Identité commune : SVG originaux et composants sans ressource distante."""

from html import escape

import streamlit as st

LOGO = (
    '<svg viewBox="0 0 32 32" fill="none" aria-hidden="true">'
    '<path d="M5 8c5-1 8 0 11 3 3-3 6-4 11-3v17c-5-1-8 0-11 3-3-3-6-4-11-3V8Z" '
    'stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>'
    '<path d="M16 11v17M10 14l3 1m7 0 3-1" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round"/></svg>'
)


def wordmark():
    return (
        '<div class="md-brand"><span class="md-login-mark">'
        + LOGO
        + (
            "</span><div><strong>MaintiDoc</strong>"
            "<small>Assistant de maintenance</small></div></div>"
        )
    )


def service_card(name, state, detail=""):
    from maintidoc.ui.presentation import label

    tone = {
        "ok": "success",
        "unavailable": "error",
        "degraded": "warning",
        "model_missing": "warning",
        "missing": "neutral",
        "disabled": "neutral",
        "unknown": "neutral",
        "cached": "success",
    }.get(state, "neutral")
    st.markdown(
        '<div class="md-service-card"><strong>' + escape(name) + "</strong>"
        '<span class="md-status md-status-'
        + tone
        + '">'
        + escape(label(state))
        + "</span><p>"
        + escape(detail)
        + "</p></div>",
        unsafe_allow_html=True,
    )

"""MaintiDoc — composants UI réutilisables.

Toutes les fonctions écrivent directement dans le contexte Streamlit courant
via ``st.markdown(…, unsafe_allow_html=True)``.
"""

from __future__ import annotations

from html import escape

import streamlit as st

# ── Status translation table ──────────────────────────────────────────

_STATUS_MAP: dict[str, tuple[str, str, str]] = {
    # raw → (dot emoji, label FR, css class suffix)
    "ok": ("●", "Disponible", "green"),
    "available": ("●", "Disponible", "green"),
    "configured": ("●", "Configuré", "green"),
    "running": ("●", "Actif", "green"),
    "true": ("●", "Oui", "green"),
    "unavailable": ("●", "Indisponible", "red"),
    "error": ("●", "Erreur", "red"),
    "false": ("●", "Non", "gray"),
    "degraded": ("●", "Dégradé", "amber"),
    "pending": ("●", "En attente", "amber"),
    "disabled": ("●", "Désactivé", "gray"),
    "missing": ("●", "Non configuré", "gray"),
    "local": ("●", "Stockage local", "blue"),
    "sqlite": ("●", "SQLite", "blue"),
    "postgresql": ("●", "PostgreSQL", "blue"),
    "synthetic_equipment_only": ("●", "Équipements fictifs", "amber"),
}


def _translate(raw: object) -> tuple[str, str, str]:
    """Return (dot, label_fr, css_suffix) for a raw status value."""
    key = str(raw).lower().strip()
    return _STATUS_MAP.get(key, ("●", str(raw), "gray"))


# ── Public helpers ────────────────────────────────────────────────────


def badge(raw: object) -> str:
    """Return HTML for a coloured status badge."""
    dot, label, css = _translate(raw)
    return f'<span class="md-badge md-badge-{css}">{dot} {escape(label)}</span>'


def render_badge(raw: object) -> None:
    """Write a badge into the current Streamlit context."""
    st.markdown(badge(raw), unsafe_allow_html=True)


def card(
    title: str,
    rows: list[tuple[str, object]],
    icon: str = "",
    note: str = "",
) -> None:
    """Render a professional service / info card.

    Parameters
    ----------
    title:
        Card heading (plain text, will be HTML-escaped).
    rows:
        List of ``(label, raw_value)`` pairs.  The *raw_value* is passed
        through the status translation table automatically.
    icon:
        Optional emoji shown before the title.
    note:
        Optional footnote rendered at the bottom of the card.
    """
    header = escape(title)
    if icon:
        header = f"{icon}&nbsp;&nbsp;{header}"
    row_html = "\n".join(
        f'<div class="md-card-row">'
        f'<span class="md-card-label">{escape(str(lbl))}</span>'
        f"{badge(val)}</div>"
        for lbl, val in rows
    )
    note_html = ""
    if note:
        note_html = f'<div class="md-card-note">{escape(note)}</div>'
    st.markdown(
        f'<div class="md-card">'
        f'<div class="md-card-header">{header}</div>'
        f"{row_html}{note_html}</div>",
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str) -> None:
    """Render the hero banner at the top of the dashboard."""
    st.markdown(
        f'<div class="md-hero"><h2>{escape(title)}</h2><p>{escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def section(title: str, icon: str = "") -> None:
    """Render a styled section header with optional icon."""
    prefix = f"{icon}&nbsp;&nbsp;" if icon else ""
    st.markdown(
        f'<div class="md-section">{prefix}{escape(title)}</div>',
        unsafe_allow_html=True,
    )


def info_panel(text: str) -> None:
    """Render a blue info panel."""
    st.markdown(
        f'<div class="md-info">{escape(text)}</div>',
        unsafe_allow_html=True,
    )


def empty_state(icon: str, text: str) -> None:
    """Render an elegant empty-state placeholder."""
    st.markdown(
        f'<div class="md-empty">'
        f'<div class="md-empty-icon">{icon}</div>'
        f'<div class="md-empty-text">{escape(text)}</div></div>',
        unsafe_allow_html=True,
    )


def chat_user(text: str) -> None:
    """Render a user chat bubble (right-aligned)."""
    st.markdown(
        f'<div class="md-chat-user">{escape(text)}</div>',
        unsafe_allow_html=True,
    )


def chat_bot(html_content: str) -> None:
    """Render a bot / assistant chat bubble (left-aligned).

    *html_content* is **not** escaped — caller is responsible for safety.
    """
    st.markdown(
        f'<div class="md-chat-bot">{html_content}</div>',
        unsafe_allow_html=True,
    )

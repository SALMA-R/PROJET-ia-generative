"""MaintiDoc — Tableau de bord industriel professionnel.

Accès exclusivement via FastAPI authentifié.  Toutes les données proviennent
du backend ; aucune statistique n'est inventée côté interface.
"""

import json
import os
from hashlib import sha256
from html import escape as html_escape
from pathlib import Path

import httpx
import streamlit as st

from maintidoc.ui.components import badge, card, empty_state, hero, info_panel, section
from maintidoc.ui.theme import inject_css

# ══════════════════════════════════════════════════════════════════════
# Page configuration & theme injection
# ══════════════════════════════════════════════════════════════════════

st.set_page_config(page_title="MaintiDoc", page_icon="🔧", layout="wide")
st.markdown(inject_css(), unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════
# Sidebar — branding, connexion, authentification
# ══════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown(
        '<div style="text-align:center;padding:0.8rem 0 0.3rem 0;">'
        '<span style="font-size:2.2rem;">🔧</span><br>'
        '<span style="font-size:1.1rem;font-weight:800;letter-spacing:0.03em;">'
        "MaintiDoc</span><br>"
        '<span style="font-size:0.72rem;opacity:0.55;">'
        "Maintenance documentaire intelligente</span></div>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    api = st.text_input(
        "🌐 URL de l'API",
        os.getenv("MAINTIDOC_APP_API_URL", "http://127.0.0.1:8003"),
        help="Adresse du serveur FastAPI MaintiDoc.",
    )

    # Demo credentials loader
    credentials_file = Path("artifacts/demo-credentials.json")
    demo_credentials: dict = {}
    if credentials_file.is_file():
        try:
            demo_credentials = json.loads(credentials_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    selected_role = None
    preset_token = ""
    if demo_credentials:
        selected_role = st.selectbox(
            "🎭 Rôle de démonstration",
            ["(Saisie manuelle)"] + list(demo_credentials.keys()),
            help="Charge automatiquement le jeton du rôle sélectionné.",
        )
        if selected_role != "(Saisie manuelle)":
            preset_token = demo_credentials.get(selected_role, "")

    token = st.text_input(
        "🔑 Jeton personnel",
        value=(preset_token if (selected_role and selected_role != "(Saisie manuelle)") else ""),
        type="password",
        help="Jeton Bearer — les droits sont vérifiés côté serveur.",
    ).strip()

# ── Session fingerprint ───────────────────────────────────────────────

fingerprint = sha256(f"{api}:{token}".encode()).hexdigest()
if st.session_state.get("full_identity") != fingerprint:
    for key in ["full_answer", "full_photo", "full_run", "full_history"]:
        st.session_state.pop(key, None)
    st.session_state.full_identity = fingerprint
st.session_state.setdefault("full_history", [])


# ══════════════════════════════════════════════════════════════════════
# HTTP helper — all requests go through the authenticated API
# ══════════════════════════════════════════════════════════════════════


def request(method: str, path: str, **kwargs) -> httpx.Response:
    """Send an authenticated request; raise ValueError on 4xx/5xx."""
    """Send an authenticated request; raise ValueError on 4xx/5xx."""
    if not path.startswith("/") or "\\" in path or "://" in path or path.startswith("//"):
        raise ValueError("Source externe refusée.")
    with httpx.Client(base_url=api, timeout=600, trust_env=False) as c:
        r = c.request(
            method,
            path,
            headers={"Authorization": f"Bearer {token}"},
            **kwargs,
        )
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", "")
        except ValueError:
            detail = r.text[:200]
        raise ValueError(f"Requête refusée ({r.status_code}) : {detail}")
    return r


# ══════════════════════════════════════════════════════════════════════
# Answer / source display
# ══════════════════════════════════════════════════════════════════════


def show_answer(value: dict, namespace: str) -> None:
    """Display an RAG answer with verified sources."""
    value = value.get("analysis", value)
    answer_text = value.get("answer", "")
    if answer_text:
        st.markdown(answer_text)
    status_raw = value.get("status", "inconnu")
    mode_raw = value.get("mode", "")
    col1, col2 = st.columns(2)
    with col1:
        st.caption(f"État : {status_raw}")
    with col2:
        st.caption(f"Mode : {mode_raw}" if mode_raw else "")
    for field, label in [
        ("observations", "🔍 Observations"),
        ("uncertainties", "⚠️ Incertitudes"),
        ("clarification", "❓ Clarification demandée"),
    ]:
        if value.get(field):
            st.markdown(f"**{label}**")
            st.markdown(value[field])
    sources = value.get("sources", value.get("citations", []))
    if not sources:
        st.info("Aucune source documentaire n'est associée à cette réponse.")
        return
    section("Sources documentaires", "📚")
    for i, source in enumerate(sources):
        doc_name = source.get("document", "—")
        page = source.get("page", "—")
        with st.expander(f"📄 {doc_name} · page {page}"):
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                st.markdown(f"**Document :** {doc_name}")
                st.markdown(f"**Page :** {page}")
            with c2:
                score = source.get("score", "—")
                st.markdown(f"**Score :** {score}")
                pid = source.get("passage_id", "")
                if pid:
                    st.markdown(f"**Passage :** `{pid}`")
            if source.get("excerpt") or source.get("quote"):
                txt = source.get("excerpt") or source.get("quote", "")
                st.markdown(
                    f"*{html_escape(txt[:300])}*" if len(txt) > 300 else f"*{html_escape(txt)}*"
                )
            path_url = source.get("source_url") or source.get("url")
            if path_url:
                with c3:
                    if st.button(
                        "📥 Source",
                        key=f"{namespace}-src-{i}-{path_url}",
                    ):
                        r = request("GET", path_url.split("#")[0])
                        ct = r.headers.get("content-type", "")
                        if ct.startswith("image/"):
                            st.image(r.content)
                        else:
                            st.download_button(
                                "Télécharger",
                                r.content,
                                "source.pdf",
                                "application/pdf",
                            )


def remember(kind: str, payload: dict) -> None:
    """Append an event to the session history."""
    st.session_state.full_history.append({"kind": kind, **payload})


# ══════════════════════════════════════════════════════════════════════
# No-token screen (login prompt)
# ══════════════════════════════════════════════════════════════════════

if not token:
    st.markdown(
        '<div class="md-login">'
        '<div class="md-login-logo">🔧</div>'
        '<div class="md-login-title">MaintiDoc</div>'
        '<div class="md-login-subtitle">'
        "Maintenance documentaire intelligente</div></div>",
        unsafe_allow_html=True,
    )
    st.info(
        "Saisissez votre jeton personnel ou sélectionnez un rôle de "
        "démonstration dans la barre latérale. Les groupes et "
        "approbations sont vérifiés côté serveur."
    )
    if demo_credentials:
        section("Comptes de démonstration disponibles", "👥")
        cols = st.columns(len(demo_credentials))
        for i, role_name in enumerate(demo_credentials):
            with cols[i]:
                card(
                    role_name,
                    [("Type", "demo")],
                    icon="👤",
                    note="Sélectionnez ce rôle dans la barre latérale.",
                )
    st.stop()

# ══════════════════════════════════════════════════════════════════════
# Authenticated section
# ══════════════════════════════════════════════════════════════════════

try:
    user = request("GET", "/me").json()
    access = tuple(user["groups"])
    if st.session_state.get("full_access") != access:
        for key in ["full_answer", "full_photo", "full_run", "full_history"]:
            st.session_state.pop(key, None)
        st.session_state.full_access = access
        st.session_state.setdefault("full_history", [])

    # ── Sidebar: user profile ─────────────────────────────────────────
    with st.sidebar:
        st.markdown("---")
        st.markdown(
            f'<div style="padding:0.5rem 0;">'
            f'<span style="font-size:0.72rem;opacity:0.5;'
            f'text-transform:uppercase;letter-spacing:0.05em;">'
            f"Connecté</span><br>"
            f'<span style="font-weight:700;font-size:0.95rem;">'
            f"👤 {html_escape(user['name'])}</span></div>",
            unsafe_allow_html=True,
        )
        for g in user["groups"]:
            st.markdown(
                f'<span class="md-badge md-badge-blue">● {html_escape(g)}</span>',
                unsafe_allow_html=True,
            )
        if user.get("can_ingest"):
            st.markdown(
                '<span class="md-badge md-badge-green">● Ingestion</span>',
                unsafe_allow_html=True,
            )
        st.caption("Droits imposés par le serveur. L'interface ne peut pas élever les privilèges.")

    # ── Equipment list (shared across tabs) ───────────────────────────
    try:
        equipment = request("GET", "/equipment").json()
    except (httpx.HTTPError, ValueError):
        equipment = []
    ids = [item["equipment_id"] for item in equipment]

    _render_cache: dict[str, object] = {}

    def get_cached(path: str):
        if path not in _render_cache:
            _render_cache[path] = request("GET", path).json()
        return _render_cache[path]

    # ══════════════════════════════════════════════════════════════════
    # TABS
    # ══════════════════════════════════════════════════════════════════

    tabs = st.tabs(
        [
            "📊 Tableau de bord",
            "💬 Assistant IA",
            "🔬 Analyse multimodale",
            "📁 Gestion documentaire",
            "🛠 Maintenance",
            "⚙️ Paramètres",
        ]
    )

    # ──────────────────────────────────────────────────────────────────
    # TAB 0 — Tableau de bord
    # ──────────────────────────────────────────────────────────────────
    with tabs[0]:
        hero(
            "Tableau de bord MaintiDoc",
            "Documentation technique · RAG · Analyse d'images · "
            "Agent LangGraph · Approbation humaine obligatoire.",
        )

        # KPI counters
        overview = request("GET", "/maintenance/overview").json()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Documents", overview.get("documents", 0))
        k2.metric("Questions", overview.get("questions", 0))
        k3.metric("Tickets", overview.get("tickets", 0))
        k4.metric("Équipements", overview.get("equipment", 0))

        scope_raw = overview.get("scope", "synthetic_equipment_only")
        st.markdown(badge(scope_raw), unsafe_allow_html=True)

        # Services health
        section("État des services", "🏗")
        col_a, col_b, col_c = st.columns(3)

        with col_a:
            try:
                mh = get_cached("/maintenance/health")
                loads = "non" if not mh.get("health_loads_models") else "oui"
                card(
                    "Maintenance API",
                    [
                        ("API", mh.get("status", "unknown")),
                        ("Base de données", mh.get("database", "unknown")),
                        ("Périmètre", mh.get("scope", "unknown")),
                    ],
                    icon="🛠",
                    note=f"Chargement de modèle : {loads}",
                )
            except (httpx.HTTPError, ValueError) as e:
                st.error(f"Maintenance API indisponible : {e}")

        with col_b:
            try:
                ih = get_cached("/infrastructure/health")
                card(
                    "Infrastructure",
                    [
                        ("Qdrant", ih.get("qdrant", "unknown")),
                        ("Ollama", ih.get("ollama", "unknown")),
                        ("Stockage", ih.get("object_backend", "unknown")),
                        ("Base", ih.get("database", "unknown")),
                    ],
                    icon="🏗",
                )
            except (httpx.HTTPError, ValueError) as e:
                st.warning(f"Infrastructure non disponible : {e}")

        with col_c:
            try:
                rh = request("GET", "/health").json()
                emb_key = "e5_small"
                emb_val = rh.get(emb_key)
                if emb_val is None:
                    emb_key = "bge_m3"
                    emb_val = rh.get(emb_key, rh.get("embeddings"))
                card(
                    "Moteur RAG",
                    [
                        ("Qdrant", rh.get("qdrant", "unknown")),
                        ("Ollama", rh.get("ollama", "unknown")),
                        ("Auth", rh.get("auth", "unknown")),
                        ("Embeddings", emb_val or "unknown"),
                    ],
                    icon="🔍",
                )
            except (httpx.HTTPError, ValueError):
                info_panel(
                    "Santé RAG non exposée dans ce profil — les tickets restent accessibles."
                )

        info_panel(
            "Les modèles multimodaux désactivés ne produisent aucune "
            "analyse IA. Cette interface ne simule jamais une "
            "fonctionnalité indisponible."
        )

    # ──────────────────────────────────────────────────────────────────
    # TAB 1 — Assistant IA
    # ──────────────────────────────────────────────────────────────────
    with tabs[1]:
        section("Poser une question", "💬")
        info_panel(
            "L'assistant recherche dans les documents indexés et "
            "génère une réponse avec citations vérifiables. Les "
            "sources sont contrôlées côté serveur."
        )

        with st.form("question"):
            question = st.text_area(
                "Question en langage naturel",
                placeholder=(
                    "Exemple : Quelle est la pression nominale de la "
                    "pompe P-100 selon le manuel technique ?"
                ),
            )
            fc1, fc2 = st.columns(2)
            with fc1:
                include_history = st.checkbox("Inclure l'historique d'un équipement")
            with fc2:
                eid = st.selectbox("Équipement (optionnel)", ["—"] + ids)
            submitted = st.form_submit_button("🔍 Rechercher et répondre", type="primary")
            if submitted and question.strip():
                with st.spinner("Recherche documentaire et génération contrôlée…"):
                    payload: dict = {"question": question}
                    if include_history and eid != "—":
                        payload["equipment_id"] = eid
                        payload["include_history"] = True
                    run = request("POST", "/agent/runs", json=payload).json()
                st.session_state.full_answer = run.get("answer") or {}
                remember("question", {"question": question, "run": run})

        if st.session_state.get("full_answer"):
            show_answer(st.session_state.full_answer, "text")

        # Session history
        section("Historique de session", "📜")
        history = st.session_state.full_history
        if not history:
            empty_state("💬", "Aucune question posée depuis la connexion.")
        for i, item in enumerate(reversed(history[-12:]), 1):
            kind = item.get("kind", "échange")
            icon = "💬" if kind == "question" else "📷"
            preview = item.get("question", "")[:60] or f"échange #{i}"
            with st.expander(f"{icon} {preview}"):
                if item.get("question"):
                    st.markdown(f"**Question :** {item['question']}")
                run_data = item.get("run", {})
                if isinstance(run_data, dict):
                    status_val = run_data.get("status", "")
                    if status_val:
                        st.markdown(badge(status_val), unsafe_allow_html=True)
                    answer_data = run_data.get("answer", {})
                    if isinstance(answer_data, dict):
                        atxt = answer_data.get("answer", "")
                        if atxt:
                            display = f"*{atxt[:200]}…*" if len(atxt) > 200 else f"*{atxt}*"
                            st.markdown(display)

        # Server runs
        section("Parcours serveur", "🔄")
        try:
            runs = request("GET", "/agent/runs").json()
            if isinstance(runs, list) and runs:
                for run_item in runs[-8:]:
                    wid = run_item.get("workflow_id", "—")[:12]
                    rstatus = run_item.get("status", "?")
                    rdate = run_item.get("created_at", "")[:16]
                    with st.expander(f"🔄 {wid}… · {rstatus} · {rdate}"):
                        st.markdown(badge(rstatus), unsafe_allow_html=True)
                        q = run_item.get("question", "")
                        if q:
                            st.markdown(f"**Question :** {q[:120]}")
            else:
                empty_state("🔄", "Aucun parcours enregistré.")
        except (httpx.HTTPError, ValueError) as e:
            st.warning(str(e))

    # ──────────────────────────────────────────────────────────────────
    # TAB 2 — Analyse multimodale
    # ──────────────────────────────────────────────────────────────────
    with tabs[2]:
        section("Analyse d'images", "🔬")

        try:
            caps = get_cached("/multimodal/capabilities")
            exec_mode = caps.get("execution_mode", "disabled")
            fmts = ", ".join(caps.get("supported_formats", [])) or "N/A"
            vis = str(caps.get("visual_search_enabled", False)).lower()
            vlm = caps.get("vlm_model", "Qwen2.5-VL-7B-Instruct")
            card(
                "Capacités multimodales",
                [
                    ("Mode d'exécution", exec_mode),
                    ("Formats supportés", fmts),
                    ("Recherche visuelle", vis),
                    ("VLM cible", vlm),
                ],
                icon="🤖",
                note=caps.get("note", ""),
            )
        except (httpx.HTTPError, ValueError):
            info_panel("Module multimodal non disponible dans ce profil d'exécution.")

        with st.form("photo"):
            photo = st.file_uploader(
                "📷 Photo d'équipement",
                type=["jpg", "jpeg", "png"],
                help="Téléversez une image JPEG ou PNG.",
            )
            question = st.text_area(
                "Question sur la photographie",
                placeholder="Décrivez ce que vous souhaitez analyser.",
            )
            analyze_btn = st.form_submit_button("🔬 Analyser", type="primary")
            if analyze_btn and photo:
                with st.spinner("Analyse de l'image et recherche des sources…"):
                    receipt = request(
                        "POST",
                        "/multimodal/photos",
                        files={
                            "file": (
                                photo.name,
                                photo.getvalue(),
                                photo.type,
                            )
                        },
                    ).json()
                    st.session_state.full_photo = request(
                        "POST",
                        "/agent/runs",
                        json={
                            "photo_id": receipt["photo_id"],
                            "question": question,
                        },
                    ).json()["answer"]
                remember(
                    "photo",
                    {
                        "question": question,
                        "answer": st.session_state.full_photo,
                    },
                )

        if st.session_state.get("full_photo"):
            exec_m = st.session_state.full_photo.get("execution_mode", "")
            if exec_m:
                st.markdown(badge(exec_m), unsafe_allow_html=True)
            show_answer(st.session_state.full_photo, "photo")

        info_panel(
            "Cible académique : Qwen2.5-VL-7B. Exécution locale "
            "désactivée tant que le modèle n'est pas autorisé et que "
            "la RAM est insuffisante (16 Go)."
        )

    # ──────────────────────────────────────────────────────────────────
    # TAB 3 — Gestion documentaire
    # ──────────────────────────────────────────────────────────────────
    with tabs[3]:
        section("Index documentaire RAG", "📚")

        try:
            docs = request("GET", "/documents").json()
            if isinstance(docs, list) and docs:
                for doc in docs:
                    dname = doc.get("name", doc.get("document_id", "—"))
                    with st.expander(f"📄 {dname}"):
                        dc1, dc2 = st.columns(2)
                        with dc1:
                            did = doc.get("document_id", "—")
                            st.markdown(f"**ID :** `{did}`")
                            ver = doc.get("version", "—")
                            st.markdown(f"**Version :** {ver}")
                            fam = doc.get("equipment_family", "—")
                            st.markdown(f"**Famille :** {fam}")
                        with dc2:
                            psg = doc.get("passages", "—")
                            st.markdown(f"**Passages :** {psg}")
                            grps = doc.get("allowed_groups", [])
                            g_txt = ", ".join(grps) or "—"
                            st.markdown(f"**Groupes :** {g_txt}")
                            if doc.get("synthetic"):
                                st.markdown(
                                    badge("synthetic"),
                                    unsafe_allow_html=True,
                                )
            else:
                empty_state("📄", "Aucun document indexé dans Qdrant.")
        except (httpx.HTTPError, ValueError) as e:
            st.warning(f"Index documentaire indisponible : {e}")

        section("Catalogue et stockage", "🗂")
        try:
            catalog = request("GET", "/catalog/documents").json()
            if isinstance(catalog, list) and catalog:
                for doc in catalog:
                    dname = doc.get("name", doc.get("document_id", "—"))
                    with st.expander(f"🗂 {dname}"):
                        did = doc.get("document_id", "—")
                        st.markdown(f"**ID :** `{did}`")
                        ver = doc.get("version", "—")
                        st.markdown(f"**Version :** {ver}")
                        fam = doc.get("equipment_family", "—")
                        st.markdown(f"**Famille :** {fam}")
                        grps = doc.get("allowed_groups", [])
                        g_txt = ", ".join(grps) or "—"
                        st.markdown(f"**Groupes :** {g_txt}")
            else:
                empty_state("🗂", "Aucun document dans le catalogue.")
        except (httpx.HTTPError, ValueError) as e:
            st.warning(f"Catalogue indisponible : {e}")

        # Ingestion form
        if user["can_ingest"]:
            section("Ingestion de documents", "📤")
            with st.form("ingestion"):
                pdf = st.file_uploader("Manuel PDF autorisé", type=["pdf"])
                ig1, ig2 = st.columns(2)
                with ig1:
                    version = st.text_input("Version", "1.0")
                    family = st.text_input("Famille", "pompes")
                with ig2:
                    groups = st.multiselect(
                        "Groupes autorisés",
                        user["groups"],
                        default=user["groups"][:1],
                    )
                    synthetic = st.checkbox("Document synthétique", value=False)
                visual = st.checkbox("Préparer les figures et l'index visuel")
                ingest_btn = st.form_submit_button("📤 Ingérer le PDF", type="primary")
                if ingest_btn and pdf:
                    fields = {
                        "metadata": json.dumps(
                            {
                                "name": pdf.name,
                                "version": version,
                                "equipment_family": family,
                                "allowed_groups": groups,
                                "synthetic": synthetic,
                            }
                        )
                    }
                    content = pdf.getvalue()
                    with st.spinner("Extraction, découpage et indexation…"):
                        ingest_result = request(
                            "POST",
                            "/catalog/ingest",
                            data=fields,
                            files={
                                "file": (
                                    pdf.name,
                                    content,
                                    "application/pdf",
                                )
                            },
                        ).json()
                        did = ingest_result.get("document_id", "—")
                        psg = ingest_result.get("passages", "?")
                        st.success(f"✅ Document ingéré : `{did}` — {psg} passages indexés.")
                        warns = ingest_result.get("warnings")
                        if warns:
                            st.warning(f"⚠️ {warns}")
                        if visual:
                            vis_r = request(
                                "POST",
                                "/multimodal/documents",
                                data={
                                    **fields,
                                    "index_visual": "true",
                                },
                                files={
                                    "file": (
                                        pdf.name,
                                        content,
                                        "application/pdf",
                                    )
                                },
                            ).json()
                            figs = vis_r.get("figures", "?")
                            st.success(f"🖼 {figs} figures indexées.")
        else:
            info_panel("Ce compte n'a pas le droit d'ingestion. La lecture reste possible.")

    # ──────────────────────────────────────────────────────────────────
    # TAB 4 — Maintenance
    # ──────────────────────────────────────────────────────────────────
    with tabs[4]:
        st.warning(
            "⚠️ Aucune intervention réelle : équipements et tickets de démonstration uniquement."
        )

        section("Équipements enregistrés", "🔩")
        if equipment:
            eq_cols = st.columns(min(len(equipment), 3))
            for idx, item in enumerate(equipment):
                with eq_cols[idx % 3]:
                    eq_id = item.get("equipment_id", "—")
                    is_syn = item.get("synthetic", False)
                    hcount = len(item.get("history", []))
                    card(
                        eq_id,
                        [("Synthétique", str(is_syn).lower())],
                        icon="🔩",
                        note=f"{hcount} entrées d'historique",
                    )
        else:
            empty_state("🔩", "Aucun équipement autorisé pour ce compte.")

        # MCP consultation
        section("Consultation MCP", "🔗")
        eid = st.selectbox(
            "Équipement",
            ids or ["Aucun équipement autorisé"],
        )
        if ids and st.button("📋 Consulter historique et tickets"):
            with st.spinner("Consultation MCP…"):
                try:
                    hist = request("GET", f"/equipment/{eid}/history").json()
                    st.markdown(f"**Historique de {eid}**")
                    if isinstance(hist, list):
                        for entry in hist[-5:]:
                            if isinstance(entry, dict):
                                dt = entry.get("date", "")
                                ev = entry.get("event", str(entry))
                                st.markdown(f"- {dt} — {ev}")
                    else:
                        st.write(hist)
                except (httpx.HTTPError, ValueError) as e:
                    st.warning(f"Historique indisponible : {e}")
                try:
                    tks = request("GET", f"/equipment/{eid}/tickets").json()
                    st.markdown(f"**Tickets de {eid}**")
                    if isinstance(tks, list):
                        for t in tks[-5:]:
                            if isinstance(t, dict):
                                tid = t.get("ticket_id", "—")
                                ttl = t.get("title", "")
                                tst = t.get("status", "?")
                                st.markdown(f"- `{tid}` — {ttl} ({tst})")
                    else:
                        st.write(tks)
                except (httpx.HTTPError, ValueError) as e:
                    st.warning(f"Tickets indisponibles : {e}")

        # Draft ticket creation
        section("Créer un ticket de maintenance", "📝")
        info_panel(
            "Le ticket ne sera créé qu'après votre approbation "
            "explicite. L'empreinte SHA-256 du brouillon est "
            "vérifiée côté serveur."
        )
        with st.form("draft"):
            df1, df2 = st.columns(2)
            with df1:
                ticket_eid = st.selectbox(
                    "Équipement du ticket",
                    ids or ["Aucun"],
                )
            with df2:
                title = st.text_input("Titre du ticket")
            description = st.text_area(
                "Description exacte à approuver",
                placeholder="Décrivez l'intervention demandée…",
            )
            draft_btn = st.form_submit_button("📝 Préparer le brouillon", type="primary")
            if draft_btn:
                with st.spinner("Préparation du brouillon…"):
                    st.session_state.full_run = request(
                        "POST",
                        "/agent/runs",
                        json={
                            "ticket": {
                                "equipment_id": ticket_eid,
                                "title": title,
                                "description": description,
                            },
                        },
                    ).json()

        run = st.session_state.get("full_run")
        if run:
            draft = run.get("draft", {})
            run_status = run.get("status", "unknown")

            card(
                "Brouillon préparé",
                [
                    ("État", run_status),
                    (
                        "ID parcours",
                        run.get("workflow_id", "—")[:16] + "…",
                    ),
                    ("Équipement", draft.get("equipment_id", "—")),
                    ("Titre", draft.get("title", "—")),
                ],
                icon="📋",
                note=draft.get("description", "")[:120],
            )

            if run_status == "awaiting_approval":
                st.warning(
                    "🔍 Vérifiez attentivement le contenu du "
                    "brouillon. Cette action crée un ticket fictif "
                    "de démonstration."
                )
                confirmed = st.checkbox("J'ai relu et j'approuve ce ticket fictif.")
                ac1, ac2 = st.columns(2)
                with ac1:
                    approve = st.button(
                        "✅ Approuver et créer",
                        disabled=not confirmed,
                        type="primary",
                    )
                with ac2:
                    cancel = st.button("❌ Annuler ce brouillon")
                if approve or cancel:
                    st.session_state.full_run = request(
                        "POST",
                        f"/agent/runs/{run['workflow_id']}/decision",
                        json={
                            "approve": bool(approve),
                            "digest": run["draft"]["digest"],
                        },
                    ).json()
                    st.rerun()
            elif run_status == "created":
                tid = run.get("ticket_id", "—")
                st.success(f"✅ Ticket créé : `{tid}`")
            elif run_status == "cancelled":
                st.info("🚫 Brouillon annulé.")

    # ──────────────────────────────────────────────────────────────────
    # TAB 5 — Paramètres
    # ──────────────────────────────────────────────────────────────────
    with tabs[5]:
        hero(
            "Configuration du système",
            "Vue d'ensemble des services, modèles et connexions.",
        )

        # 1. Telegram
        section("Configuration Telegram", "📱")
        try:
            tg = request("GET", "/telegram/status").json()
            card(
                "Bot Telegram",
                [
                    ("Configuré", str(tg.get("configured", False)).lower()),
                    ("Actif", str(tg.get("running", False)).lower()),
                    ("Activé", str(tg.get("enabled", False)).lower()),
                ],
                icon="📱",
                note=tg.get("note", ""),
            )
        except (httpx.HTTPError, ValueError) as e:
            st.warning(f"Telegram non disponible : {e}")

        # 2. Modèles IA
        section("Modèles IA", "🤖")
        try:
            caps = get_cached("/multimodal/capabilities")
            card(
                "Vision / VLM",
                [
                    (
                        "Mode d'exécution",
                        caps.get("execution_mode", "disabled"),
                    ),
                    (
                        "VLM cible",
                        caps.get("vlm_model", "Qwen2.5-VL-7B-Instruct"),
                    ),
                ],
                icon="🤖",
                note=caps.get(
                    "note",
                    "Modèle non chargé — RAM insuffisante ou non autorisé.",
                ),
            )
        except (httpx.HTTPError, ValueError):
            card(
                "Vision / VLM",
                [("Mode d'exécution", "disabled")],
                icon="🤖",
                note="Route non disponible dans ce profil.",
            )

        # 3. Vision artificielle
        section("Vision artificielle", "👁")
        try:
            caps2 = get_cached("/multimodal/capabilities")
            vis_en = str(caps2.get("visual_search_enabled", False)).lower()
            fmts2 = ", ".join(caps2.get("supported_formats", [])) or "N/A"
            card(
                "CLIP / Recherche visuelle",
                [
                    ("Recherche visuelle", vis_en),
                    ("Formats supportés", fmts2),
                ],
                icon="👁",
            )
        except (httpx.HTTPError, ValueError):
            card(
                "CLIP / Recherche visuelle",
                [("Recherche visuelle", "disabled")],
                icon="👁",
                note="Non disponible dans ce profil.",
            )

        # 4. Recherche vectorielle
        section("Recherche vectorielle", "🔍")
        try:
            ih = get_cached("/infrastructure/health")
            card(
                "Qdrant",
                [
                    ("État", ih.get("qdrant", "unknown")),
                    ("Stockage", ih.get("object_backend", "unknown")),
                ],
                icon="🔍",
            )
        except (httpx.HTTPError, ValueError):
            card(
                "Qdrant",
                [("État", "unknown")],
                icon="🔍",
                note="Infrastructure non disponible.",
            )

        # 5. Base de données
        section("Base de données", "🗄")
        try:
            mh = get_cached("/maintenance/health")
            card(
                "Base de données",
                [
                    ("Moteur", mh.get("database", "sqlite")),
                    ("État API", mh.get("status", "unknown")),
                    ("Périmètre", mh.get("scope", "unknown")),
                ],
                icon="🗄",
            )
        except (httpx.HTTPError, ValueError):
            card(
                "Base de données",
                [("Moteur", "sqlite"), ("État", "unknown")],
                icon="🗄",
            )

        # 6. Stockage
        section("Stockage objet", "📦")
        try:
            ih2 = get_cached("/infrastructure/health")
            backend = ih2.get("object_backend", "local")
            minio_st = ih2.get("minio", "unavailable")
            note_st = (
                "Stockage local — MinIO optionnel non configuré." if backend == "local" else ""
            )
            card(
                "Stockage objet",
                [("Backend", backend), ("MinIO", minio_st)],
                icon="📦",
                note=note_st,
            )
        except (httpx.HTTPError, ValueError):
            card(
                "Stockage objet",
                [("Backend", "local")],
                icon="📦",
                note="Infrastructure non disponible.",
            )

        # 7. Permissions et sécurité
        section("Permissions et sécurité", "🔐")
        card(
            "Compte connecté",
            [
                ("Utilisateur", user["name"]),
                ("Groupes", ", ".join(user["groups"])),
                (
                    "Ingestion",
                    str(user.get("can_ingest", False)).lower(),
                ),
                ("Authentification", "configured"),
            ],
            icon="🔐",
            note=("Droits vérifiés côté serveur. Le jeton n'est jamais affiché."),
        )
        st.markdown(f"**URL de l'API :** `{api}`")
        st.caption("ACL/RBAC imposés par le serveur — l'interface ne peut pas élever les droits.")

# ══════════════════════════════════════════════════════════════════════
# Error handling
# ══════════════════════════════════════════════════════════════════════

except ValueError as error:
    err_msg = str(error)
    if "401" in err_msg:
        st.error(f"🔒 Authentification requise (Erreur 401) : {err_msg}")
    elif "403" in err_msg:
        st.error(f"⛔ Accès refusé (Erreur 403) : {err_msg}")
    else:
        st.error(f"⚠️ Erreur de validation : {err_msg}")
except httpx.ConnectError:
    st.error(
        f"🔌 Connexion impossible à l'API ({api}). Vérifiez que le serveur FastAPI est démarré."
    )
except (httpx.HTTPError, KeyError) as error:
    st.error(f"Service indisponible ou refusé ({error}). Vérifiez le jeton et les services.")

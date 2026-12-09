"""Les six pages de l'interface existante ; une seule page calculée par interaction."""

import json
from html import escape

import streamlit as st

from maintidoc.ui.client import APIError
from maintidoc.ui.presentation import document_list, label, render_answer, source_button

PAGES = [
    "Tableau de bord",
    "Assistant IA",
    "Analyse multimodale",
    "Gestion documentaire",
    "Maintenance et tickets",
    "Paramètres",
]


def page_header(title, description):
    st.caption("MAINTIDOC / ESPACE DE MAINTENANCE")
    st.title(title)
    st.write(description)


def safe_get(client, path, default=None):
    try:
        return client.get(path)
    except APIError as exc:
        st.warning(str(exc))
        return default


def equipment_ids(client):
    return [item["equipment_id"] for item in safe_get(client, "/equipment", [])]


def go(page):
    st.session_state.md_page = page


def dashboard(client, user):
    page_header(
        "Votre espace de maintenance",
        "Documents techniques, preuves vérifiables et décisions maîtrisées.",
    )
    st.info("Démonstration académique · les équipements DEMO-P100 et DEMO-C200 sont fictifs.")
    overview = safe_get(client, "/maintenance/overview", {})
    docs, errors = document_list(client)
    metrics = st.columns(4)
    metrics[0].metric(
        "Documents consultables",
        len(docs) if not errors else f"≥ {len(docs)}",
        help="Documents autorisés. Le symbole ≥ signale un index indisponible.",
    )
    metrics[1].metric("Équipements", overview.get("equipment", "—"))
    metrics[2].metric("Tickets ouverts", overview.get("tickets_open", overview.get("tickets", "—")))
    metrics[3].metric(
        "Tickets créés", overview.get("tickets_created", overview.get("tickets", "—"))
    )
    if errors:
        st.caption(
            "Catalogue disponible partiellement : le nombre de documents "
            "indexés ne peut pas être confirmé."
        )
    st.subheader("Accès rapides")
    for column, title, description in zip(
        st.columns(3),
        ["Assistant IA", "Gestion documentaire", "Maintenance et tickets"],
        [
            "Interroger les manuels et consulter les citations.",
            "Importer, organiser et consulter vos PDF.",
            "Consulter l'historique et préparer un ticket.",
        ],
        strict=True,
    ):
        with column, st.container(border=True, key=f"quick-{PAGES.index(title)}"):
            st.markdown(f"**{title}**")
            st.write(description)
            st.button("Ouvrir", key=f"go-{title}", on_click=go, args=(title,), width="stretch")
    st.subheader("État des services")
    health = safe_get(client, "/infrastructure/health", {})
    if health.get("qdrant_mode") == "local":
        st.caption("Qdrant local · stockage distinct du serveur Docker · un seul backend.")
    for column, name, key in zip(
        st.columns(4),
        ["FastAPI", "Base de données", "Qdrant", "Ollama"],
        [None, "database", "qdrant", "ollama"],
        strict=True,
    ):
        with column, st.container(border=True):
            st.markdown(f"**{name}**")
            state = "ok" if key is None else health.get(key, "unknown")
            status_text = label(state)
            tone = {
                "ok": "success",
                "unavailable": "error",
                "degraded": "warning",
                "pending": "warning",
            }.get(state, "neutral")
            st.markdown(
                f'<span class="md-status md-status-{tone}">● {escape(status_text)}</span>',
                unsafe_allow_html=True,
            )
    st.subheader("Activité enregistrée")
    runs = safe_get(client, "/agent/runs", [])
    if runs:
        st.dataframe(
            [
                {
                    "Demande": row.get("question") or "Brouillon de ticket",
                    "État": label(row.get("status")),
                }
                for row in runs
            ],
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("Aucun parcours enregistré pour votre identité.")
    with st.expander("Comprendre l'architecture"):
        st.write(
            "Interface → FastAPI → LangGraph → recherche documentaire ou "
            "MCP → réponse et validation humaine."
        )
        st.caption(
            "Qdrant : recherche · Ollama : génération locale · SQL : "
            "historique et tickets · stockage privé : PDF et photographies."
        )


def assistant(client, user):
    page_header(
        "Assistant IA", "Des réponses fondées sur vos documents, avec leurs références exactes."
    )
    left, right = st.columns([4, 1])
    with right:
        if st.button("Nouvelle conversation", width="stretch"):
            st.session_state.md_private_chat = []
            st.session_state.pop("md_sources", None)
    with left:
        st.caption("Le modèle et l'index doivent être disponibles. Aucun résultat n'est simulé.")
    suggestions = [
        "Quelle est la pression nominale de la pompe P-100 ?",
        "À quelle fréquence faut-il contrôler le filtre ?",
    ]
    with st.expander("Exemples de questions pour les manuels synthétiques"):
        for i, question in enumerate(suggestions):
            st.button(
                question,
                key=f"suggest-{i}",
                on_click=lambda q=question: st.session_state.update(md_private_question=q),
                width="stretch",
            )
    chat = st.session_state.setdefault("md_private_chat", [])
    for i, exchange in enumerate(chat):
        with st.chat_message("user"):
            st.write(exchange["question"])
        with st.chat_message("assistant"):
            render_answer(client, exchange["answer"], f"chat-{i}")
    ids = equipment_ids(client)
    with st.form("question"):
        question = st.text_area(
            "Votre question",
            key="md_private_question",
            placeholder="Posez une question précise sur vos documents…",
            max_chars=2000,
        )
        col1, col2 = st.columns(2)
        history = col1.checkbox("Consulter aussi l'historique MCP", key="md_private_history_flag")
        eid = col2.selectbox("Équipement concerné", ["Aucun"] + ids, key="md_private_history_eid")
        submitted = st.form_submit_button("Envoyer la question", type="primary")
    if submitted:
        if len(question.strip()) < 3:
            st.warning("Saisissez une question d'au moins trois caractères.")
        elif history and eid == "Aucun":
            st.warning("Sélectionnez l'équipement dont vous souhaitez consulter l'historique.")
        else:
            try:
                with st.spinner("Recherche des sources et préparation de la réponse…"):
                    run = client.post(
                        "/agent/runs",
                        json={
                            "question": question,
                            "include_history": history,
                            "equipment_id": eid if eid != "Aucun" else None,
                        },
                    )
                chat.append({"question": question, "answer": run["answer"]})
                del chat[:-12]
                st.rerun()
            except APIError as exc:
                st.error(str(exc))
                st.info(
                    "Votre question n'a pas reçu de réponse. Vérifiez "
                    "Qdrant, Ollama et la mémoire disponible dans Paramètres."
                )


def multimodal(client, user):
    page_header(
        "Analyse multimodale",
        "Croiser une photographie, une question et des preuves documentaires autorisées.",
    )
    caps = safe_get(client, "/multimodal/capabilities", {})
    mode = caps.get("execution_mode", "disabled")
    st.caption("Modèle prévu : " + caps.get("model_id", "non renseigné"))
    if mode == "disabled":
        st.warning(
            "Analyse IA désactivée. Le VLM réel n'est pas chargé ; "
            "aucune photographie ne sera interprétée."
        )
    elif mode == "simulated":
        st.warning("Mode simulé : aucune validation d'un modèle visuel réel.")
    if not caps.get("visual_search_enabled"):
        st.info(
            "Recherche CLIP désactivée. Son activation exige un cache "
            "vérifié et suffisamment de mémoire."
        )
    with st.expander("Activer les modèles réels ultérieurement"):
        st.write(
            "Consultez docs/phases/L2.2_INTEGRATION_VLM.md et "
            "L2.3_RECHERCHE_VISUELLE.md. Les poids doivent être acquis avec votre accord, "
            "validés puis activés un modèle à la fois."
        )
    ids = equipment_ids(client)
    photo = st.file_uploader(
        "Photographie JPEG ou PNG",
        type=["jpg", "jpeg", "png"],
        max_upload_size=8,
        key="md_private_photo_upload",
    )
    if photo:
        if photo.size > caps.get("max_photo_bytes", 8 * 1024 * 1024):
            st.error("La photographie dépasse la limite de 8 Mo.")
            return
        st.image(
            photo.getvalue(),
            caption="Photographie envoyée — aucune analyse implicite",
            width="stretch",
        )
    with st.form("photo"):
        eid = st.selectbox(
            "Équipement photographié", ["Non précisé"] + ids, key="md_private_photo_eid"
        )
        question = st.text_area(
            "Que souhaitez-vous vérifier ?", max_chars=2000, key="md_private_photo_question"
        )
        submitted = st.form_submit_button(
            "Analyser la photographie", type="primary", disabled=mode == "disabled"
        )
    if submitted and photo and len(question.strip()) >= 3:
        try:
            with st.spinner("Préparation privée de la photo et vérification des preuves…"):
                receipt = client.post(
                    "/multimodal/photos", files={"file": (photo.name, photo.getvalue(), photo.type)}
                )
                result = client.post(
                    "/agent/runs",
                    json={
                        "question": question,
                        "photo_id": receipt["photo_id"],
                        "equipment_id": None if eid == "Non précisé" else eid,
                    },
                )
            st.session_state.md_private_photo_result = result["answer"]
        except APIError as exc:
            st.error(str(exc))
    elif submitted:
        st.warning("Ajoutez une photographie et une question d'au moins trois caractères.")
    if st.session_state.get("md_private_photo_result"):
        render_answer(client, st.session_state.md_private_photo_result, "photo")


def documents(client, user):
    page_header(
        "Gestion documentaire",
        "Des originaux privés, des métadonnées explicites et une indexation traçable.",
    )
    docs, errors = document_list(client)
    if errors:
        st.warning(
            "L'index textuel est indisponible. Les PDF du catalogue "
            "restent consultables ; leur présence ne garantit pas leur recherche par le RAG."
        )
    col1, col2 = st.columns([2, 1])
    query = col1.text_input(
        "Rechercher un document", placeholder="Nom ou version", key="md_private_document_query"
    )
    family = col2.selectbox(
        "Famille d'équipements",
        ["Toutes"] + sorted({d.get("equipment_family", "Non renseignée") for d in docs}),
        key="md_private_document_filter",
    )
    filtered = [
        d
        for d in docs
        if query.casefold() in (d.get("name", "") + " " + d.get("version", "")).casefold()
        and (family == "Toutes" or d.get("equipment_family") == family)
    ]
    if not filtered:
        st.info(
            "Aucun document à afficher. Un compte autorisé peut préparer "
            "un PDF ci-dessous, sans charger de modèle."
        )
    for doc in filtered:
        with st.expander(f"{doc['name']} · version {doc.get('version', '—')}"):
            st.caption(f"{doc.get('equipment_family', '—')} · {label(doc['index_status'])}")
            if doc.get("synthetic"):
                st.info("Manuel synthétique de démonstration.")
            st.write("Groupes autorisés : " + ", ".join(doc.get("allowed_groups", [])))
            source_button(
                client,
                {**doc, "document": doc["name"], "page": 1},
                "document-" + doc["document_id"],
            )
    if not user.get("can_ingest"):
        st.caption(
            "Votre compte dispose de droits de consultation. "
            "L'importation nécessite une autorisation d'ingestion."
        )
        return
    st.subheader("Ajouter un PDF autorisé")
    with st.form("ingestion"):
        pdf = st.file_uploader("Manuel PDF", type=["pdf"], key="md_private_pdf_upload")
        c1, c2 = st.columns(2)
        version = c1.text_input(
            "Version du document", "1.0", max_chars=40, key="md_private_document_version"
        )
        equipment_family = c2.text_input(
            "Famille du document", "pompes", max_chars=80, key="md_private_document_family"
        )
        groups = st.multiselect(
            "Groupes autorisés à consulter le document", user["groups"], default=user["groups"][:1]
        )
        synthetic = st.checkbox("Ce document est synthétique (démonstration)")
        action = st.radio(
            "Traitement", ["Préparer le PDF sans modèle", "Indexer pour l'assistant RAG"]
        )
        visual = st.checkbox("Préparer également les figures et schémas")
        submit = st.form_submit_button("Importer le PDF", type="primary")
    if submit:
        if not pdf or not groups:
            st.warning("Sélectionnez un PDF et au moins un groupe autorisé.")
            return
        if pdf.size > 20 * 1024 * 1024:
            st.error("La limite est de 20 Mo par PDF.")
            return
        fields = {
            "metadata": json.dumps(
                {
                    "name": pdf.name,
                    "version": version,
                    "equipment_family": equipment_family,
                    "allowed_groups": groups,
                    "synthetic": synthetic,
                }
            )
        }
        try:
            with st.spinner("Vérification et conservation du document…"):
                path = "/catalog/prepare" if action.startswith("Préparer") else "/catalog/ingest"
                result = client.post(
                    path, data=fields, files={"file": (pdf.name, pdf.getvalue(), "application/pdf")}
                )
                if visual:
                    client.post(
                        "/multimodal/documents",
                        data={**fields, "index_visual": "false"},
                        files={"file": (pdf.name, pdf.getvalue(), "application/pdf")},
                    )
            st.success(
                "PDF conservé et consultable."
                if path.endswith("prepare")
                else "PDF indexé pour la recherche textuelle."
            )
            for warning in result.get("warnings", []):
                st.warning(warning)
            st.caption("Actualisez la liste pour retrouver le document.")
        except APIError as exc:
            st.error(str(exc))
    st.button("Actualiser la liste", on_click=lambda: None)


def maintenance(client, user):
    page_header(
        "Maintenance et tickets",
        "Consulter l'historique, préparer une demande et décider avant toute création.",
    )
    ids = equipment_ids(client)
    if not ids:
        st.info(
            "Aucun équipement autorisé. Vérifiez votre groupe ou "
            "initialisez les équipements de démonstration."
        )
        return
    eid = st.selectbox("Équipement de démonstration", ids, key="md_private_equipment_selected")
    st.caption("Équipement fictif · aucune intervention sur un système industriel réel.")
    if st.button("Consulter l'historique et les tickets via MCP"):
        try:
            with st.spinner("Lecture autorisée via le serveur MCP…"):
                st.session_state.md_private_equipment = {
                    "id": eid,
                    "history": client.get(f"/equipment/{eid}/history"),
                    "tickets": client.get(f"/equipment/{eid}/tickets"),
                }
        except APIError as exc:
            st.error(str(exc))
    info = st.session_state.get("md_private_equipment", {})
    if info.get("id") == eid:
        st.subheader("Historique de maintenance")
        rows = info["history"].get("history", [])
        if rows:
            st.dataframe(
                [
                    {"Date": r.get("date", "—"), "Intervention": r.get("description", "")}
                    for r in rows
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("Aucune intervention enregistrée.")
        st.subheader("Tickets existants")
        if info["tickets"]:
            st.dataframe(
                [
                    {
                        "Titre": t["title"],
                        "État": label(t.get("status")),
                        "Identifiant": t["ticket_id"],
                    }
                    for t in info["tickets"]
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("Aucun ticket enregistré pour cet équipement.")
    st.subheader("Préparer un ticket")
    with st.form("draft"):
        title = st.text_input("Titre du ticket", max_chars=200, key="md_private_ticket_title")
        description = st.text_area(
            "Description exacte à faire approuver",
            max_chars=4000,
            key="md_private_ticket_description",
        )
        submit = st.form_submit_button("Préparer le brouillon", type="primary")
    if submit:
        if len(title.strip()) < 3 or len(description.strip()) < 3:
            st.warning("Le titre et la description doivent contenir au moins trois caractères.")
        else:
            try:
                st.session_state.md_private_run = client.post(
                    "/agent/runs",
                    json={
                        "ticket": {
                            "equipment_id": eid,
                            "title": title.strip(),
                            "description": description.strip(),
                        }
                    },
                )
            except APIError as exc:
                st.error(str(exc))
    run = st.session_state.get("md_private_run")
    if not run:
        return
    st.subheader("Validation humaine")
    st.write(label(run["status"]))
    draft = run.get("draft", {})
    with st.container(border=True):
        st.caption("CONTENU EXACT DU BROUILLON")
        st.write("Équipement : " + draft.get("equipment_id", "—"))
        st.markdown("**" + draft.get("title", "") + "**")
        st.text(draft.get("description", ""))
        st.caption("Empreinte liée à l'approbation : " + draft.get("digest", "—"))
    with st.expander("Parcours LangGraph exécuté"):
        st.write(" → ".join(run.get("trace", [])))
    if run["status"] == "awaiting_approval":
        st.warning("Le workflow est interrompu. Aucun ticket n'a encore été créé.")
        confirmed = st.checkbox(
            "J'approuve explicitement le contenu exact de ce ticket fictif.",
            key="md_private_confirm_" + run["workflow_id"],
        )
        approve = st.button("Approuver et créer le ticket", type="primary", disabled=not confirmed)
        cancel = st.button("Annuler le brouillon")
        if approve or cancel:
            try:
                st.session_state.md_private_run = client.post(
                    f"/agent/runs/{run['workflow_id']}/decision",
                    json={"approve": bool(approve), "digest": draft["digest"]},
                )
                st.session_state.pop("md_private_equipment", None)
                st.rerun()
            except APIError as exc:
                st.error(str(exc))
    elif run["status"] == "created":
        st.success("Ticket créé : " + run["ticket"]["ticket_id"])
    elif run["status"] == "cancelled":
        st.info("Brouillon annulé. Aucun ticket n'a été créé par cette décision.")


def settings(client, user):
    page_header(
        "Paramètres et état du système", "Des informations vérifiées, sans affichage de secrets."
    )
    resources = safe_get(client, "/system/resources", {})
    ram = resources.get("memory_available_gib")
    c1, c2, c3 = st.columns(3)
    c1.metric(
        "RAM disponible", f"{ram:.2f} Gio" if isinstance(ram, (float, int)) else "Non mesurée"
    )
    profile = {"light": "Léger", "academic": "Académique"}.get(
        resources.get("profile"), "Non vérifié"
    )
    c2.metric("Profil actif", profile)
    with c3, st.container(border=True, key="identity-card"):
        st.caption("Identité")
        st.write(user["name"])
    health = safe_get(client, "/infrastructure/health", {})
    rag = safe_get(client, "/health", {})
    st.caption(
        "Mode Qdrant : " + ("moteur local" if health.get("qdrant_mode") == "local" else "serveur")
    )
    caps = safe_get(client, "/multimodal/capabilities", {})
    states = rag.get("services", {})
    rows = [{"Service": "FastAPI", "État": "Disponible"}]
    rows += [
        {"Service": name, "État": label(health.get(key, "unknown"))}
        for name, key in [
            ("Qdrant", "qdrant"),
            ("Ollama", "ollama"),
            ("Base de données", "database"),
        ]
    ]
    rows += [
        {"Service": "VLM", "État": label(caps.get("execution_mode", "disabled"))},
        {"Service": "CLIP", "État": "Activé" if caps.get("visual_search_enabled") else "Désactivé"},
        {
            "Service": "Embeddings",
            "État": label(states.get("e5_small", states.get("bge_m3", "unknown"))),
        },
    ]
    st.dataframe(rows, hide_index=True, width="stretch")
    st.write("Modèle de génération : " + str(resources.get("llm_model", "Non vérifié")))
    st.write("Encodeur textuel : " + str(rag.get("embedding_model", "Non vérifié")))
    st.caption("Groupes autorisés : " + ", ".join(user["groups"]))
    st.caption("Importation PDF : " + ("autorisée" if user.get("can_ingest") else "non autorisée"))
    ids = equipment_ids(client)
    if st.button("Vérifier la connexion MCP", disabled=not ids):
        try:
            client.get(f"/equipment/{ids[0]}/history")
            st.success("Serveur MCP vérifié : lecture réelle d'un historique autorisé.")
        except APIError as exc:
            st.error(str(exc))
    st.caption(
        "MCP est vérifié à la demande ; sa disponibilité n'est pas déduite de l'état de FastAPI."
    )
    telegram = safe_get(client, "/telegram/status", {})
    st.write("Bot Telegram : " + ("Actif" if telegram.get("running") else "Non démarré"))
    st.caption("Le jeton Telegram et les jetons personnels ne sont jamais affichés sur cette page.")


RENDERERS = dict(
    zip(PAGES, [dashboard, assistant, multimodal, documents, maintenance, settings], strict=True)
)

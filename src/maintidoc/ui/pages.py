"""Les six pages de l'interface existante ; une seule page calculée par interaction."""

import json

import streamlit as st

from maintidoc.ui.client import APIError
from maintidoc.ui.design import service_card
from maintidoc.ui.presentation import document_list, label, render_answer, source_button

PAGES = [
    "Tableau de bord",
    "Assistant IA",
    "Analyse multimodale",
    "Gestion documentaire",
    "Maintenance et tickets",
    "Paramètres",
    "Évaluation et performances",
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
            st.markdown(
                "**"
                + ("Bibliothèque documentaire" if title == "Gestion documentaire" else title)
                + "**"
            )
            st.write(description)
            st.button(
                "Ouvrir",
                key=f"go-{title}",
                on_click=go,
                args=(title,),
                width="stretch",
                icon=":material/arrow_forward:",
            )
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
        with column:
            state = "ok" if key is None else health.get(key, "unknown")
            service_card(name, state, "État contrôlé par FastAPI pour cette session.")
    st.subheader("Activité récente")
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
    from maintidoc.ui.conversation import assistant as conversation

    conversation(client, user)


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
        "Bibliothèque documentaire",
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
            detail_key = "md_private_document_details_" + doc["document_id"]
            if st.button(
                "Voir les métadonnées", key="details-" + doc["document_id"], icon=":material/info:"
            ):
                try:
                    st.session_state[detail_key] = client.get(
                        f"/catalog/documents/{doc['document_id']}/details"
                    )
                except APIError as exc:
                    st.warning(str(exc))
            detail = st.session_state.get(detail_key, {})
            st.caption(
                "Pages : "
                + str(detail.get("pages", "non renseignées"))
                + " · Index visuel : "
                + label(detail.get("visual_index", "unknown"))
            )
            for figure in detail.get("figures", []):
                st.caption(
                    "Visuel extrait " + figure["figure_id"] + " · page " + str(figure["page"])
                )
                source_button(
                    client,
                    figure,
                    "library-" + doc["document_id"] + "-" + figure["figure_id"],
                )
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
            "Famille du document", user["groups"][0], max_chars=80, key="md_private_document_family"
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


def evaluation(client, user):
    page_header(
        "Évaluation et performances", "Des mesures observées, jamais des valeurs de démonstration."
    )
    data = safe_get(client, "/evaluation/summary", {})
    tests = data.get("tests", {})
    cols = st.columns(3)
    for col, title, key in zip(
        cols,
        ["Tests réussis", "Tests échoués", "Tests ignorés"],
        ["passed", "failed", "skipped"],
        strict=True,
    ):
        col.metric(title, tests.get(key) if tests.get(key) is not None else "Non évalué")
    st.caption("Tests logiciels · ils ne valident pas la qualité des modèles multimodaux.")
    st.subheader("Comparaison du reranker")
    rows = [
        {
            "Configuration": row["configuration"],
            "nDCG@5": row.get("ndcg@5") if row.get("ndcg@5") is not None else "Non évalué",
            "MRR@10": row.get("mrr@10") if row.get("mrr@10") is not None else "Non évalué",
        }
        for row in data.get("configurations", [])
    ]
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("Non évalué : aucun résultat expérimental réel disponible.")
    if not data.get("comparison_evaluated"):
        st.caption("800 à 1 500 triplets vérifiés, entraînement et test tenu à l’écart requis.")
    st.subheader("Scénarios et qualité")
    st.write(
        "Scénarios revus : "
        + str(data.get("scenario_reviewed", "Non vérifié"))
        + " / environ 150 attendus."
    )
    st.caption("Citations soutenant les affirmations, latence p50/p95, mémoire GPU : Non évalué.")
    st.info("Les objectifs du professeur ne sont pas des résultats acquis.")


def settings(client, user):
    page_header("Paramètres et état du système", "Des contrôles réels, sans affichage de secrets.")
    st.button("Actualiser les statuts", icon=":material/refresh:")
    resources = safe_get(client, "/system/resources", {})
    health = safe_get(client, "/infrastructure/health", {})
    rag = safe_get(client, "/health", {})
    caps = safe_get(client, "/multimodal/capabilities", {})
    st.subheader("Profil et ressources")
    c1, c2, c3 = st.columns(3)
    ram = resources.get("memory_available_gib")
    c1.metric(
        "RAM disponible", f"{ram:.2f} Gio" if isinstance(ram, (int, float)) else "Non mesurée"
    )
    c2.metric(
        "Profil actif",
        {"light": "Léger", "academic": "Académique"}.get(resources.get("profile"), "Non vérifié"),
    )
    c3.metric("Moteur Qdrant", "Local" if health.get("qdrant_mode") == "local" else "Serveur")
    st.subheader("Services")
    names = [
        ("FastAPI", "ok", "Identité vérifiée côté serveur."),
        (
            "Base de données",
            health.get("database", "unknown"),
            "Métadonnées et équipements fictifs.",
        ),
        ("Qdrant", health.get("qdrant", "unknown"), "Collection du profil actif."),
        (
            "Ollama",
            health.get("ollama", "unknown"),
            "Processus local ; modèles non chargés par ce contrôle.",
        ),
    ]
    for col, (name, state, detail) in zip(st.columns(4), names, strict=True):
        with col:
            service_card(name, state, detail)
    st.subheader("Modèles IA")
    states = rag.get("services", {})
    col1, col2, col3 = st.columns(3)
    with col1:
        service_card(
            "Embeddings",
            states.get("e5_small", states.get("bge_m3", "unknown")),
            str(rag.get("embedding_model", resources.get("embedding_model", "Non vérifié"))),
        )
    with col2:
        service_card(
            "VLM",
            "disabled" if caps.get("execution_mode", "disabled") == "disabled" else "unknown",
            caps.get("model_id", "Non configuré"),
        )
    with col3:
        service_card(
            "CLIP multilingue",
            "unknown" if caps.get("visual_search_enabled") else "disabled",
            "L’activation ne constitue pas une évaluation du modèle.",
        )
    st.caption(caps.get("reason", "Modèles visuels non vérifiés sur ce poste."))
    st.write("Génération : " + str(resources.get("llm_model", "Non vérifié")))
    st.subheader("Identité et autorisations")
    st.write(user["name"])
    st.caption("Groupes : " + ", ".join(user["groups"]))
    st.caption("Importation PDF : " + ("autorisée" if user.get("can_ingest") else "non autorisée"))
    st.subheader("Connexion MCP")
    ids = equipment_ids(client)
    if st.button("Vérifier la connexion MCP", disabled=not ids, icon=":material/hub:"):
        try:
            client.get(f"/equipment/{ids[0]}/history")
            st.session_state.md_private_mcp_verified = True
        except APIError as exc:
            st.session_state.md_private_mcp_verified = False
            st.error(str(exc))
    verified = st.session_state.get("md_private_mcp_verified")
    if verified is True:
        st.success("Lecture réelle d’un historique autorisé réussie lors du dernier contrôle.")
    else:
        st.caption("Non vérifié" if verified is None else "Indisponible lors du dernier contrôle")
    st.subheader("Telegram")
    telegram = safe_get(client, "/telegram/status", {})
    service_card(
        "Bot Telegram",
        "ok"
        if telegram.get("running")
        else ("disabled" if telegram.get("configured") else "missing"),
        "Compte BotFather et liaison d’identités privées requis ; aucun jeton n’est affiché.",
    )
    with st.expander("Configuration avancée et outils détaillés"):
        st.caption(
            "L’adresse de l’API se règle dans Changer de compte. "
            "Les modèles nécessitent une autorisation d’acquisition et une mémoire suffisante."
        )
        st.button(
            "Ouvrir l’analyse détaillée",
            on_click=go,
            args=("Analyse multimodale",),
            icon=":material/image_search:",
        )
        st.caption(
            "L’analyse photographique est intégrée à l’assistant principal. "
            "Cette vue détaillée reste disponible pour les diagnostics du module."
        )


RENDERERS = {
    "Tableau de bord": dashboard,
    "Assistant IA": assistant,
    "Analyse multimodale": multimodal,
    "Gestion documentaire": documents,
    "Maintenance et tickets": maintenance,
    "Paramètres": settings,
    "Évaluation et performances": evaluation,
}

"""Conversation multimodale : transport HTTP réel, preuves et approbation serveur."""

from io import BytesIO
from uuid import uuid4

import streamlit as st
from PIL import Image, ImageOps

from maintidoc.ui.client import APIError
from maintidoc.ui.presentation import label, source_button


def preview_photo(content):
    """Aperçu borné seulement ; la validation et les droits restent côté serveur."""
    if not content or len(content) > 8 * 1024 * 1024:
        raise ValueError("Photo vide ou trop volumineuse.")
    with Image.open(BytesIO(content)) as source:
        if source.format not in {"JPEG", "PNG"} or source.width * source.height > 12_000_000:
            raise ValueError("Format ou dimensions non autorisés.")
        image = ImageOps.exif_transpose(source).convert("RGB")
        image.thumbnail((512, 512))
        return image


def active_chat():
    conversations = st.session_state.setdefault("md_private_conversations", {})
    cid = st.session_state.get("md_private_conversation_id")
    if cid not in conversations:
        cid = uuid4().hex
        conversations[cid] = {
            "title": "Conversation sans titre",
            "messages": st.session_state.get("md_private_chat", []),
        }
        st.session_state.md_private_conversation_id = cid
    st.session_state.md_private_chat = conversations[cid]["messages"]
    return conversations[cid]["messages"]


def new_conversation():
    cid = uuid4().hex
    st.session_state.setdefault("md_private_conversations", {})[cid] = {
        "title": "Conversation sans titre",
        "messages": [],
    }
    st.session_state.md_private_conversation_id = cid
    st.session_state.md_private_chat = []
    st.session_state.pop("md_sources", None)
    st.session_state.pop("md_private_question", None)
    st.session_state.pop("md_private_context_choice", None)
    st.session_state.md_private_photo_epoch = st.session_state.get("md_private_photo_epoch", 0) + 1


def choose_conversation(cid):
    st.session_state.md_private_photo_epoch = st.session_state.get("md_private_photo_epoch", 0) + 1
    st.session_state.md_private_conversation_id = cid
    st.session_state.pop("md_sources", None)
    st.session_state.pop("md_private_context_choice", None)


def append_exchange(question, run, kind="question", photo_id=None):
    chat = active_chat()
    chat.append(
        {
            "question": question,
            "answer": run.get("answer", {}),
            "run": run,
            "kind": kind,
            "photo_id": photo_id,
        }
    )
    cid = st.session_state.md_private_conversation_id
    if len(chat) == 1:
        st.session_state.md_private_conversations[cid]["title"] = question[:70]
    st.session_state.pop("md_private_context_choice", None)


def sidebar(client):
    active_chat()
    st.caption("ÉQUIPEMENT AUTORISÉ")
    try:
        ids = [item["equipment_id"] for item in client.get("/equipment")]
    except APIError as exc:
        st.warning(str(exc))
        ids = []
    st.selectbox("Équipement actif", ["Aucun"] + ids, key="md_private_active_equipment")
    st.caption("Équipements fictifs uniquement.")
    st.caption("CONVERSATIONS RÉCENTES")
    for cid, conversation in reversed(list(st.session_state.md_private_conversations.items())):
        st.button(
            conversation["title"],
            help=conversation["title"],
            key="md_private_conversation_" + cid,
            on_click=choose_conversation,
            args=(cid,),
            width="stretch",
            type="secondary" if cid == st.session_state.md_private_conversation_id else "tertiary",
            icon=":material/forum:",
        )
    with st.expander("Demandes enregistrées sur le serveur"):
        st.caption("Chaque parcours est conservé par FastAPI pour votre identité.")
        try:
            runs = client.get("/agent/runs")
            if not runs:
                st.caption("Aucune demande enregistrée.")
            for item in runs[:15]:
                fid = item["workflow_id"]
                title = item.get("question") or "Brouillon de ticket"
                if st.button(title[:44] + " · " + label(item.get("status")), key="saved-" + fid):
                    run = client.get("/agent/runs/" + fid)
                    new_conversation()
                    append_exchange(title, run, "ticket" if run.get("draft") else "question")
                    st.rerun()
        except APIError as exc:
            st.warning(str(exc))


def response_text(value):
    result = value.get("analysis", value)
    mode = value.get("execution_mode", result.get("mode", "none"))
    st.caption(f"{label(result.get('status'))} · {label(mode)}")
    if mode == "simulated":
        st.warning("Simulation : ce résultat ne valide aucun modèle réel.")
    st.markdown(result.get("answer") or "Aucune réponse documentaire dans ce parcours.")
    if result.get("clarification_question"):
        st.info(result["clarification_question"])
    if result.get("clarification"):
        clarification = result["clarification"]
        st.info(
            clarification.get("question", "Précisez votre demande.")
            if isinstance(clarification, dict)
            else str(clarification)
        )


def ticket_decision(client, exchange, key):
    run = exchange.get("run", {})
    draft = run.get("draft")
    if not draft:
        return
    with st.container(border=True):
        st.markdown("**Brouillon de maintenance · équipement fictif**")
        st.caption(label(run.get("status")))
        st.write("Équipement : " + draft.get("equipment_id", "—"))
        st.write(draft.get("title", ""))
        st.text(draft.get("description", ""))
        with st.expander("Contenu approuvé et empreinte"):
            st.code(draft.get("digest", "—"), language=None)
            st.caption("Toute modification exige un nouveau brouillon et un nouvel accord.")
        if run.get("status") == "awaiting_approval":
            st.warning("LangGraph est interrompu. Aucun ticket n'a encore été créé.")
            confirmed = st.checkbox(
                "J'approuve explicitement le contenu exact de ce ticket fictif.",
                key=f"md_private_consent_{key}",
            )
            a, b = st.columns(2)
            approve = a.button(
                "Approuver et créer le ticket",
                key=f"approve-{key}",
                type="primary",
                disabled=not confirmed,
            )
            cancel = b.button("Annuler le brouillon", key=f"cancel-{key}")
            if approve or cancel:
                try:
                    result = client.post(
                        f"/agent/runs/{run['workflow_id']}/decision",
                        json={"approve": bool(approve), "digest": draft["digest"]},
                    )
                    for conversation in st.session_state.md_private_conversations.values():
                        for item in conversation["messages"]:
                            if item.get("run", {}).get("workflow_id") == run["workflow_id"]:
                                item["run"] = result
                                item["answer"] = result.get("answer", {})
                    st.session_state.pop("md_private_equipment", None)
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))
        elif run.get("status") == "created":
            st.success("Ticket créé : " + run.get("ticket", {}).get("ticket_id", ""))
        elif run.get("status") == "cancelled":
            st.info("Brouillon annulé. Aucun ticket créé par cette décision.")


def evidence(client, exchange):
    st.subheader("Preuves et contexte")
    if not exchange:
        st.info("Les sources, figures et résultats MCP apparaîtront après une demande.")
        st.caption("Aucune analyse, citation ou mesure n'est préremplie.")
        return
    run = exchange.get("run", {})
    eid = run.get("request", {}).get("equipment_id")
    if eid:
        st.caption("Équipement : " + eid + " · démonstration")
    value = exchange.get("answer", {})
    result = value.get("analysis", value)
    run = exchange.get("run", {})
    st.caption("OBSERVATIONS VISUELLES")
    observations = result.get("observations", [])
    if not observations:
        st.caption("Aucune observation visuelle produite pour cette demande.")
    for item in observations:
        st.info(item.get("description", "") if isinstance(item, dict) else str(item))
    for item in result.get("uncertainties", []):
        st.warning(
            "Incertitude : "
            + (item.get("explanation", "") if isinstance(item, dict) else str(item))
        )
    st.caption("RÉFÉRENCES DOCUMENTAIRES")
    sources = result.get("sources") or result.get("citations") or []
    if not sources:
        st.caption(
            "Aucune source citée ; ce parcours ne constitue pas une réponse documentaire vérifiée."
        )
    fid = run.get("workflow_id", "session")
    for i, source in enumerate(sources):
        title = (
            f"[{source.get('number', i + 1)}] {source.get('document', 'Document')}"
            f" · p. {source.get('page', '—')}"
        )
        with st.expander(title, expanded=i == 0):
            st.caption("Version " + str(source.get("version", "non renseignée")))
            if source.get("figure_id"):
                st.write("Figure : " + source["figure_id"])
            quote = source.get("quote") or source.get("excerpt")
            if quote:
                st.text(quote)
            source_button(client, source, f"proof-{fid}-{i}")
            if source.get("pdf_url"):
                source_button(
                    client, {**source, "source_url": source["pdf_url"]}, f"proof-pdf-{fid}-{i}"
                )
    st.caption("CONTEXTE MCP")
    history = run.get("history")
    if history is None:
        st.caption("Historique non consulté pour cette demande.")
    else:
        st.write(history.get("equipment_id", "Équipement de démonstration"))
        for event in history.get("history", []):
            st.write(f"{event.get('date', '—')} · {event.get('description', '')}")
        if not history.get("history"):
            st.caption("Historique consulté : aucune intervention retournée.")
    if run.get("open_tickets") is not None:
        st.caption("TICKETS CONSULTÉS VIA MCP")
        rows = run["open_tickets"]
        if rows:
            st.dataframe(
                [
                    {
                        "Identifiant": t.get("ticket_id"),
                        "Titre": t.get("title"),
                        "Statut": label(t.get("status")),
                    }
                    for t in rows
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("Aucun ticket retourné pour cet équipement.")
    if run.get("ticket"):
        st.write("Ticket MCP : " + run["ticket"]["ticket_id"])
        st.caption("Statut : " + label(run["ticket"].get("status")))
    with st.expander("Traçabilité du parcours"):
        st.caption("Identifiant du workflow")
        st.code(fid, language=None)
        st.caption("Nœuds traversés (un nœud peut décider de ne pas appeler d’outil).")
        names = {
            "identity": "Droits d’accès",
            "analyze": "Analyse de la demande",
            "retrieve": "Recherche / réponse",
            "history": "Besoins MCP",
            "verify_sources": "Vérification des références",
            "respond": "Réponse",
            "draft": "Brouillon éventuel",
            "human_approval": "Approbation humaine",
            "execute": "Création autorisée",
        }
        st.write(
            " → ".join(names.get(n, n) for n in run.get("trace", [])) or "Trace non disponible."
        )
        for operation in run.get("operations", []):
            if operation.get("component") == "mcp":
                st.caption("Outil effectivement consulté : " + operation.get("tool", ""))
        budget = run.get("execution", {})
        if budget:
            st.caption(
                f"{budget.get('mcp_calls', 0)} appels MCP · "
                f"{budget.get('model_calls', 0)} appels de modèle · "
                f"{budget.get('automatic_seconds', 0):.1f} s de traitement automatique"
            )
        st.caption("Routage : règles françaises bornées ; aucun plan de LLM n’est simulé.")
        prompt = run.get("prompt", {})
        if prompt:
            st.caption("Prompt " + prompt.get("version", "non renseigné"))
            st.code(prompt.get("sha256", ""), language=None)
        st.caption("Les scores de recherche ne sont pas des probabilités de diagnostic.")


def submit_exchange(client, question, files, caps):
    """Un seul envoi HTTP vers LangGraph ; fichiers contrôlés avant transfert privé."""
    if len(question.strip()) < 3:
        st.warning("Précisez votre question en trois caractères au minimum.")
        return
    try:
        body = {"question": question.strip()}
        eid = st.session_state.get("md_private_active_equipment", "Aucun")
        if eid != "Aucun":
            body["equipment_id"] = eid
        if files:
            photo = files[0]
            preview_photo(photo.getvalue())
            if caps.get("execution_mode", "disabled") == "disabled":
                st.warning(
                    "Analyse photographique indisponible : "
                    + caps.get(
                        "reason",
                        "le VLM est désactivé. Envoyez une question sans photo "
                        "pour le RAG textuel.",
                    )
                )
                return
            receipt = client.post(
                "/multimodal/photos", files={"file": (photo.name, photo.getvalue(), photo.type)}
            )
            body["photo_id"] = receipt["photo_id"]
        with st.spinner("Recherche de preuves et consultation des outils nécessaires…"):
            run = client.post("/agent/runs", json=body)
        append_exchange(question.strip(), run, photo_id=body.get("photo_id"))
        st.rerun()
    except (ValueError, OSError, Image.DecompressionBombError):
        st.error("Photo illisible : utilisez un JPEG/PNG de 8 Mo et 12 mégapixels au maximum.")
    except APIError as exc:
        st.error(str(exc))
        st.caption("Aucune réponse n’est fabriquée. Consultez l’état des services dans Paramètres.")


def assistant(client, user):
    st.caption("MAINTIDOC / ASSISTANT MULTIMODAL")
    st.title("Une question. Des preuves. Une décision maîtrisée.")
    st.caption(
        "Interrogez vos manuels, joignez une photo et consultez la maintenance en une demande."
    )
    chat = active_chat()
    try:
        caps = client.get("/multimodal/capabilities")
    except APIError:
        caps = {"execution_mode": "disabled", "reason": "Le service multimodal ne répond pas."}
    with st.container(key="conversation-layout"):
        center, right = st.columns([1.9, 1], gap="large")
    with center:
        if not chat:
            equipment = client.get("/equipment")
            first_id = equipment[0]["equipment_id"] if equipment else "l’équipement sélectionné"
            primary_question = (
                "Quelle est la pression nominale de la pompe P-100 ?"
                if "pompes" in user["groups"]
                else f"Quelles consignes sont documentées pour {first_id} ?"
            )
            st.subheader("Comment puis-je vous aider ?")
            st.caption(
                "Documents autorisés, historique de maintenance et tickets soumis à votre accord."
            )
            for i, question in enumerate(
                [
                    primary_question,
                    f"Consulte l’historique et les tickets ouverts de {first_id}.",
                    primary_question + " Consulte les dernières interventions "
                    "et prépare un ticket de contrôle.",
                ]
            ):
                st.button(
                    question,
                    key=f"suggest-{i}",
                    icon=":material/arrow_outward:",
                    on_click=lambda q=question: st.session_state.update(
                        {
                            "md_private_composer_"
                            + str(st.session_state.get("md_private_photo_epoch", 0)): q
                        }
                    ),
                    width="stretch",
                )
        for i, exchange in enumerate(chat):
            with st.chat_message("user", avatar=":material/person:"):
                st.write(exchange["question"])
                if exchange.get("photo_id"):
                    st.caption("Photographie privée jointe à cette demande.")
            with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                response_text(exchange.get("answer", {}))
                run = exchange.get("run", {})
                if run.get("ticket_clarification"):
                    st.info(run["ticket_clarification"])
                tools = [
                    o.get("tool") for o in run.get("operations", []) if o.get("component") == "mcp"
                ]
                if tools:
                    st.caption("Consultation MCP effectuée : " + ", ".join(tools))
                if exchange.get("kind") == "history" or run.get("history"):
                    st.caption("Historique disponible dans le panneau de preuves.")
                ticket_decision(
                    client, exchange, f"{st.session_state.md_private_conversation_id}-{i}"
                )
        if caps.get("execution_mode", "disabled") == "disabled":
            st.caption(
                "Photographies : analyse désactivée sur ce profil. "
                "Les services textuels et MCP sont vérifiés au moment de la demande."
            )
        with st.expander("Disponibilité de la recherche multimodale", expanded=False):
            st.caption(
                caps.get("reason")
                or "Le VLM doit être configuré et vérifié avant une analyse réelle."
            )
            st.caption(
                "Recherche visuelle CLIP : "
                + (
                    "activée, à évaluer"
                    if caps.get("visual_search_enabled")
                    else "désactivée ; poids et mémoire requis."
                )
            )
        submitted = st.chat_input(
            "Écrivez votre question ou joignez une photographie…",
            key="md_private_composer_" + str(st.session_state.get("md_private_photo_epoch", 0)),
            accept_file=True,
            file_type=["jpg", "jpeg", "png"],
            max_upload_size=8,
            max_chars=2000,
        )
        st.caption(
            "Une photographie · JPEG ou PNG · 8 Mo maximum. "
            "L’ajout et la suppression se font dans la zone de saisie."
        )
        if submitted:
            question = submitted if isinstance(submitted, str) else submitted.text
            files = [] if isinstance(submitted, str) else submitted.files
            submit_exchange(client, question, files, caps)
    with right, st.container(key="evidence-panel"):
        with st.expander("Sources et contexte", expanded=bool(chat)):
            selected = chat[-1] if chat else None
            if len(chat) > 1:
                index = st.selectbox(
                    "Preuves de la demande",
                    range(len(chat)),
                    index=len(chat) - 1,
                    format_func=lambda i: chat[i]["question"][:60],
                    key="md_private_context_choice",
                )
                selected = chat[index]
            evidence(client, selected)

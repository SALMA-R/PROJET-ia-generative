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
    st.button("Nouvelle conversation", on_click=new_conversation, width="stretch")
    st.caption("CONVERSATIONS DE CETTE SESSION")
    for cid, conversation in reversed(list(st.session_state.md_private_conversations.items())):
        st.button(
            conversation["title"][:44],
            key="md_private_conversation_" + cid,
            on_click=choose_conversation,
            args=(cid,),
            width="stretch",
            type="primary" if cid == st.session_state.md_private_conversation_id else "secondary",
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
    if run.get("ticket"):
        st.write("Ticket MCP : " + run["ticket"]["ticket_id"])
        st.caption("Statut : " + label(run["ticket"].get("status")))
    with st.expander("Traçabilité du parcours"):
        st.caption("Identifiant du workflow")
        st.code(fid, language=None)
        st.write(" → ".join(run.get("trace", [])) or "Trace non disponible.")
        prompt = run.get("prompt", {})
        if prompt:
            st.caption("Prompt " + prompt.get("version", "non renseigné"))
            st.code(prompt.get("sha256", ""), language=None)
        st.caption("Les scores de recherche ne sont pas des probabilités de diagnostic.")


def assistant(client, user):
    st.caption("MAINTIDOC / ASSISTANT DOCUMENTAIRE")
    st.title("Une question. Des preuves. Une décision maîtrisée.")
    st.write("Assistant documentaire multimodal et agentique pour la maintenance.")
    with st.container(key="conversation-layout"):
        center, right = st.columns([1.8, 1], gap="large")
    chat = active_chat()
    eid = st.session_state.get("md_private_active_equipment", "Aucun")
    with center:
        st.subheader("Conversation")
        st.caption("Équipement : " + eid + " · démonstration sur équipements fictifs.")
        if not chat:
            st.info(
                "Posez une question sur vos documents autorisés, avec une "
                "photographie si le VLM est disponible."
            )
        for i, exchange in enumerate(chat):
            with st.chat_message("user"):
                st.write(exchange["question"])
                if exchange.get("photo_id"):
                    st.caption("Photographie privée jointe à cette demande.")
            with st.chat_message("assistant"):
                if exchange.get("kind") == "ticket":
                    st.write("Le brouillon est prêt pour votre relecture.")
                elif exchange.get("kind") == "history":
                    st.write(
                        "L'historique a été consulté via le serveur MCP. Consultez "
                        "le volet de preuves."
                    )
                else:
                    response_text(exchange.get("answer", {}))
                ticket_decision(
                    client, exchange, f"{st.session_state.md_private_conversation_id}-{i}"
                )
        with st.expander("Exemples pour les manuels synthétiques"):
            for i, question in enumerate(
                [
                    "Quelle est la pression nominale de la pompe P-100 ?",
                    "À quelle fréquence faut-il contrôler le filtre ?",
                ]
            ):
                st.button(
                    question,
                    key=f"suggest-{i}",
                    on_click=lambda q=question: st.session_state.update(md_private_question=q),
                    width="stretch",
                )
        try:
            caps = client.get("/multimodal/capabilities")
        except APIError as exc:
            st.warning(str(exc))
            caps = {}
        mode = caps.get("execution_mode", "disabled")
        photo = st.file_uploader(
            "Joindre une photographie JPEG ou PNG",
            type=["jpg", "jpeg", "png"],
            max_upload_size=8,
            key="md_private_conversation_photo_"
            + str(st.session_state.get("md_private_photo_epoch", 0)),
        )
        if mode == "disabled":
            st.caption(
                "VLM indisponible : les questions textuelles restent "
                "possibles. Aucune analyse visuelle n'est simulée."
            )
        elif mode == "simulated":
            st.warning("VLM simulé : ce mode ne valide pas une analyse visuelle réelle.")
        invalid_photo = False
        if not caps.get("visual_search_enabled"):
            st.caption("CLIP désactivé : la recherche visuelle réelle n’est pas validée ici.")
        if photo:
            if photo.size > caps.get("max_photo_bytes", 8 * 1024 * 1024):
                st.error("Photographie trop volumineuse : limite de 8 Mo.")
                return
            try:
                st.image(
                    preview_photo(photo.getvalue()),
                    caption="Photographie envoyée, sans analyse implicite",
                    width=360,
                )
            except (ValueError, OSError, Image.DecompressionBombError):
                invalid_photo = True
                st.error(
                    "Photographie illisible ou dimensions excessives. Choisissez "
                    "un JPEG/PNG valide, limité à 8 Mo et 12 mégapixels."
                )
            if mode == "disabled":
                st.warning(
                    "Retirez la photo pour poser une question textuelle, ou "
                    "configurez un VLM réel après vérification des ressources."
                )
        with st.form("question"):
            question = st.text_area(
                "Votre question",
                key="md_private_question",
                placeholder="Interrogez un manuel, un voyant ou une procédure…",
                max_chars=2000,
            )
            history = st.checkbox("Consulter aussi l'historique MCP", key="md_private_history_flag")
            submitted = st.form_submit_button(
                "Envoyer la question",
                type="primary",
                disabled=invalid_photo or bool(photo and mode == "disabled"),
            )
        if submitted:
            if len(question.strip()) < 3:
                st.warning("Saisissez une question d'au moins trois caractères.")
            elif history and eid == "Aucun":
                st.warning("Sélectionnez un équipement autorisé dans la navigation.")
            else:
                try:
                    with st.spinner("Recherche des sources et vérification de la réponse…"):
                        body = {
                            "question": question.strip(),
                            "equipment_id": None if eid == "Aucun" else eid,
                            "include_history": history,
                        }
                        if photo:
                            receipt = client.post(
                                "/multimodal/photos",
                                files={"file": (photo.name, photo.getvalue(), photo.type)},
                            )
                            body["photo_id"] = receipt["photo_id"]
                        run = client.post("/agent/runs", json=body)
                    append_exchange(question.strip(), run, photo_id=body.get("photo_id"))
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))
                    st.info(
                        "Aucune réponse n'a été ajoutée. Consultez les services et "
                        "les ressources dans Paramètres."
                    )
        if st.button("Consulter l'historique MCP", disabled=eid == "Aucun"):
            try:
                with st.spinner("Consultation MCP via LangGraph…"):
                    run = client.post(
                        "/agent/runs", json={"equipment_id": eid, "include_history": True}
                    )
                append_exchange("Consulter l'historique de " + eid, run, "history")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))
        with st.expander("Préparer un ticket dans cette conversation"):
            st.caption(
                "Saisissez le contenu exact. Ce brouillon ne constitue ni un "
                "diagnostic IA ni une intervention réelle."
            )
            with st.form("conversation-ticket"):
                title = st.text_input(
                    "Titre du ticket", max_chars=200, key="md_private_chat_ticket_title"
                )
                description = st.text_area(
                    "Description exacte à faire approuver",
                    max_chars=4000,
                    key="md_private_chat_ticket_description",
                )
                prepare = st.form_submit_button("Préparer le brouillon", disabled=eid == "Aucun")
            if prepare:
                if len(title.strip()) < 3 or len(description.strip()) < 3:
                    st.warning("Titre et description : au moins trois caractères chacun.")
                else:
                    try:
                        run = client.post(
                            "/agent/runs",
                            json={
                                "ticket": {
                                    "equipment_id": eid,
                                    "title": title.strip(),
                                    "description": description.strip(),
                                }
                            },
                        )
                        append_exchange("Préparer le ticket : " + title.strip(), run, "ticket")
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))
    with right, st.container(border=True, key="evidence-panel"):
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

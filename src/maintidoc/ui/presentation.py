"""Réponses, sources et états affichés en français, sans HTML documentaire actif."""

import streamlit as st

from maintidoc.ui.client import APIError

STATUS = {
    "answered": "Réponse documentée",
    "no_source": "Aucune source pertinente",
    "clarification": "Précision nécessaire",
    "unverified": "Preuves insuffisantes",
    "awaiting_approval": "Validation humaine attendue",
    "created": "Ticket créé",
    "completed": "Parcours terminé",
    "cancelled": "Annulé",
    "pending": "En attente",
    "approved": "Approuvé",
    "open": "Ouvert",
    "closed": "Clôturé",
    "generative": "Génération locale",
    "extractive": "Extraits documentaires",
    "none": "Sans génération",
    "disabled": "Désactivé",
    "local": "Local",
    "simulated": "Simulation — modèle réel non validé",
    "ok": "Disponible",
    "cached": "Cache présent",
    "configured": "Configuré",
    "missing": "Absent",
    "unavailable": "Indisponible",
    "degraded": "Disponibilité partielle",
    "indexed": "Indexé",
    "prepared": "Préparé — non indexé",
    "unknown": "Non vérifié",
    "tool_result": "Consultation d’outils",
    "model_missing": "Modèle absent",
    "not_configured": "Non configuré",
    "no_visuals": "Aucun visuel extrait",
}


def label(value):
    return STATUS.get(value, str(value or "Non renseigné"))


def source_button(client, source, key):
    path = source.get("source_url") or source.get("url")
    if not path:
        return
    cache = st.session_state.setdefault("md_sources", {})
    if st.button("Consulter la source", key=f"open-{key}"):
        try:
            response = client.request("GET", path.split("#")[0])
            if len(cache) >= 6:
                cache.pop(next(iter(cache)))
            cache[key] = (response.content, response.headers.get("content-type", ""))
        except APIError as exc:
            st.error(str(exc))
    if key in cache:
        content, mime = cache[key]
        if mime.startswith("image/"):
            st.image(content, caption="Figure documentaire autorisée", width="stretch")
        elif mime.startswith("application/pdf"):
            st.download_button(
                "Télécharger le PDF",
                content,
                "source.pdf",
                "application/pdf",
                key=f"download-{key}",
            )
            page_number = source.get("page", 1)
            st.caption(f"Page {page_number} du fichier original autorisé.")
            try:
                import pymupdf

                with pymupdf.open(stream=content, filetype="pdf") as pdf:
                    if type(page_number) is not int or not 1 <= page_number <= len(pdf):
                        raise ValueError("Page non valide.")
                    page = pdf[page_number - 1]
                    scale = min(512 / page.rect.width, 700 / page.rect.height)
                    image = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
                    st.image(
                        image.tobytes("png"),
                        caption=f"Aperçu sécurisé · page {page_number}",
                        width="stretch",
                    )
            except (ValueError, RuntimeError):
                st.warning("Aperçu indisponible : consultez le PDF original téléchargé.")


def render_answer(client, value, key):
    result = value.get("analysis", value)
    mode = value.get("execution_mode", result.get("mode", "none"))
    st.caption(f"{label(result.get('status'))} · {label(mode)}")
    if mode == "simulated":
        st.warning("Résultat simulé : ce contenu ne valide pas un modèle réel.")
    st.markdown(result.get("answer") or "Aucune réponse exploitable n'a été produite.")
    for observation in result.get("observations", []):
        text = (
            observation.get("description", "")
            if isinstance(observation, dict)
            else str(observation)
        )
        st.info(text)
    for item in result.get("uncertainties", []):
        text = item.get("explanation", "") if isinstance(item, dict) else str(item)
        st.warning("Incertitude : " + text)
    clarification = result.get("clarification")
    if clarification:
        st.info(
            clarification.get("question", "Précisez votre demande.")
            if isinstance(clarification, dict)
            else str(clarification)
        )
    sources = result.get("sources") or result.get("citations") or []
    if sources:
        st.markdown("**Sources vérifiables**")
    for i, source in enumerate(sources):
        title = f"{source.get('document', 'Document')} · page {source.get('page', '—')}"
        if source.get("figure_id"):
            title += f" · figure {source['figure_id']}"
        with st.expander(title):
            st.caption("Version " + str(source.get("version", "non renseignée")))
            quote = source.get("quote") or source.get("excerpt")
            if quote:
                st.text(quote)
            source_button(client, source, f"{key}-{i}")


def document_list(client):
    """Fusion de vrais documents autorisés ; aucun zéro inventé si une source manque."""
    merged, errors = {}, []
    for path in ["/catalog/documents", "/documents"]:
        try:
            items = client.get(path)
            for item in items:
                metadata = item.get("metadata", item)
                did = item["document_id"]
                indexed = path == "/documents" or item.get("index_status", "indexed") == "indexed"
                previous = merged.get(did, {})
                merged[did] = {
                    **metadata,
                    "document_id": did,
                    "index_status": "indexed"
                    if indexed or previous.get("index_status") == "indexed"
                    else "prepared",
                    "source_url": f"/catalog/documents/{did}/file"
                    if path == "/catalog/documents"
                    else f"/documents/{did}/file",
                }
        except APIError as exc:
            errors.append(str(exc))
    return list(merged.values()), errors

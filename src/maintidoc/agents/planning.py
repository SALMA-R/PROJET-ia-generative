"""Routage français explicite et borné ; composition de brouillon, aucun diagnostic."""

import re
import unicodedata


def normalized(text):
    return "".join(
        c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c)
    )


def plan_request(request, equipment):
    req = dict(request)
    text = normalized(req.get("question", ""))
    history = bool(req.get("include_history")) or bool(
        re.search(
            r"historique|interventions?|entretiens? precedents?|dernieres? maintenances?", text
        )
    )
    ticket = bool(req.get("ticket")) or bool(
        re.search(r"(?:prepar\w*|propos\w*|ouvr\w*|cre\w*|redig\w*)[^.!?]{0,55}ticket", text)
    )
    open_tickets = bool(
        re.search(r"tickets? (?:ouverts?|existants?|en cours)|liste des tickets", text)
    )
    eid = req.get("equipment_id") or (req.get("ticket") or {}).get("equipment_id")
    explicit = re.findall(r"\bDEMO-[A-Z0-9-]{1,60}\b", req.get("question", "").upper())
    candidates = set(explicit)
    for item in equipment:
        code = item["equipment_id"].removeprefix("DEMO-")
        compact = re.sub(r"[^a-z0-9]", "", code.lower())
        words = re.findall(r"[a-z]+[- ]?\d+", text)
        if any(re.sub(r"[^a-z0-9]", "", word) == compact for word in words):
            candidates.add(item["equipment_id"])
    conflict = len(candidates) > 1 or bool(eid and candidates and eid not in candidates)
    if not eid and len(candidates) == 1:
        eid = next(iter(candidates))
    req["equipment_id"] = eid
    req["include_history"] = history
    technical = bool(
        re.search(
            r"pression|filtre|voyant|alarme|signif|procedure|manuel|temperature|consigne", text
        )
    )
    documentary = bool(req.get("photo_id")) or bool(
        text and (technical or not (history or open_tickets))
    )
    needs_equipment = conflict or bool((history or ticket or open_tickets) and not eid)
    original = req.get("question", "")
    documentary_question = original.split("?", 1)[0] + "?" if "?" in original else original
    documentary_question = (
        re.split(
            r"(?i)\b(?:consulte[zr]?|pr[ée]pare[zr]?|propose[zr]?|r[ée]dige[zr]?)\b",
            documentary_question,
            maxsplit=1,
        )[0].strip(" .;")
        or original
    )
    return req, {
        "router": "french_rules_v1",
        "documentary_question": documentary_question,
        "history": history,
        "open_tickets": open_tickets,
        "draft_ticket": ticket,
        "documentary": documentary,
        "conditional_ticket": bool(re.search(r"si necessaire|si besoin", text)),
        "needs_equipment": needs_equipment,
        "clarification": "Précisez un seul équipement autorisé pour cette demande."
        if needs_equipment
        else None,
    }


def supported_draft(request, answer, history):
    """Résumé traçable de données disponibles, jamais une panne inventée par un LLM."""
    result = answer.get("analysis", answer)
    sources = result.get("sources") or result.get("citations") or []
    events = (history or {}).get("history", [])
    if result.get("status") != "answered" or not sources:
        return None
    sections = [
        "DEMANDE DE CONTRÔLE — aucun diagnostic garanti.",
        "Demande utilisateur : " + request.get("question", "")[:600],
        "Réponse documentaire vérifiée : " + result.get("answer", "")[:1300],
    ]
    for source in sources[:3]:
        sections.append(
            f"Source : {source.get('document', 'Document')} ; "
            f"page {source.get('page')} ; "
            + (source.get("quote") or source.get("excerpt") or "")[:350]
        )
    if events:
        sections.append(
            "Historique MCP de démonstration : "
            + "; ".join(
                str(e.get("date", "")) + " : " + str(e.get("description", "")) for e in events[:3]
            )[:650]
        )
    sections.append("À relire et approuver par une personne habilitée avant création.")
    return {
        "equipment_id": request["equipment_id"],
        "title": "Demande de contrôle — " + request["equipment_id"],
        "description": "\n\n".join(sections)[:4000],
    }

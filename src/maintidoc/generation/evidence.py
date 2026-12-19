"""Références de courts extraits récupérés ; texte des citations fixé côté serveur."""

import json
import re


def evidence_catalog(passages: str):
    decoded = json.loads(passages)
    if not isinstance(decoded, list) or len(decoded) > 8:
        raise ValueError("Passages hors limites.")
    data, lookup = [], {}
    for passage in decoded:
        text, pid = passage["text"], passage["passage_id"]
        if not isinstance(text, str) or not isinstance(pid, str) or len(text) > 10000:
            raise ValueError("Passage invalide.")
        # Les limites restent des positions du texte source ; aucune reformulation.
        for block in re.finditer(r"\S(?:.*?\S)?(?=\n\s*\n|\Z)", text, re.S):
            start, end = block.span()
            for offset in range(start, end, 1200):
                quote = text[offset : min(offset + 1200, end)]
                if not 20 <= len(quote) <= 1200:
                    continue
                key = f"E{len(lookup) + 1}"
                lookup[key] = {"passage_id": pid, "quote": quote}
                data.append({"id": key, "text": quote})
    return data, lookup


def resolve_evidence(raw: str, lookup: dict) -> str:
    decoded = json.loads(raw)
    answer, ids = decoded["answer"], decoded["evidence_ids"]
    if (
        not isinstance(answer, str)
        or not isinstance(ids, list)
        or len(ids) > 4
        or any(not isinstance(key, str) or key not in lookup for key in ids)
    ):
        raise ValueError("Référence de preuve inconnue.")
    return json.dumps(
        {"answer": answer, "evidence": [lookup[key] for key in dict.fromkeys(ids)]},
        ensure_ascii=False,
    )

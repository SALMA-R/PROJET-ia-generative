"""Exports d'annotation fondés sur les vrais passages ; jamais marqués vérifiés."""

from maintidoc.training.triplets import Passage, VerifiedTriplet


def passage_for_review(chunk, equipment_id):
    meta = chunk["metadata"]
    return Passage(
        passage_id=chunk["passage_id"],
        text=chunk["text"],
        document_id=chunk["document_id"],
        document_group=equipment_id,
        document=meta["name"],
        version=meta["version"],
        page=chunk["page"],
        equipment_family=meta["equipment_family"],
        allowed_groups=meta["allowed_groups"],
        source_sha256=chunk["content_sha256"],
        modality="text",
    )


def proposals(documents, indexed):
    rows = []
    for document in documents:
        if not document.get("title"):
            continue
        did = document["document_id"]
        candidates = [
            other
            for other in documents
            if other["document_id"] != did
            and other.get("title")
            and other["equipment_id"] == document["equipment_id"]
        ]
        negative = candidates[0]
        rows.append(
            VerifiedTriplet(
                example_id="proposal-" + did,
                query_id="query-" + did,
                question=f"Que précise « {document['title']} » pour {document['equipment_id']} ?",
                question_document_ids=[did],
                query_groups=document["metadata"]["allowed_groups"],
                positive=passage_for_review(indexed[did][0], document["equipment_id"]),
                hard_negative=passage_for_review(
                    indexed[negative["document_id"]][0], negative["equipment_id"]
                ),
                negative_rationale="Même équipement mais autre document ; difficulté "
                "et non-pertinence "
                "à vérifier par deux personnes avant toute utilisation.",
                annotator="A_RENSEIGNER_ANNOTATEUR",
                reviewer="A_RENSEIGNER_RELECTEUR",
                verified=False,
                synthetic=True,
                source_permission=document["license"],
            )
        )
    return rows

"""Fusion de rangs uniquement, avec recontrôle ACL avant fusion et reranking."""

import math
from collections.abc import Callable, Mapping, Sequence

from maintidoc.ingestion.models import SearchHit
from maintidoc.multimodal.contracts import TextReranker
from maintidoc.multimodal.search_models import FusedResult, RetrievalEvidence, VisualResult
from maintidoc.multimodal.visual_search import VisualSearchService
from maintidoc.security.auth import Principal


def text_evidence(hit: SearchHit) -> RetrievalEvidence:
    chunk = hit.chunk
    metadata = chunk.metadata
    return RetrievalEvidence(
        key=f"text:{chunk.document_id}:{chunk.passage_id}",
        modality="text",
        document_id=chunk.document_id,
        document=metadata.name,
        version=metadata.version,
        page=chunk.page,
        equipment_family=metadata.equipment_family,
        allowed_groups=tuple(metadata.allowed_groups),
        passage_id=chunk.passage_id,
        text=chunk.text,
    )


def visual_evidence(hit: VisualResult) -> RetrievalEvidence:
    item, asset = hit.prepared, hit.prepared.asset
    metadata = asset.metadata
    return RetrievalEvidence(
        key=f"image:{asset.document_id}:{asset.asset_id}",
        modality="image",
        document_id=asset.document_id,
        document=metadata.name,
        version=metadata.version,
        page=asset.page,
        equipment_family=metadata.equipment_family,
        allowed_groups=tuple(metadata.allowed_groups),
        asset_id=asset.asset_id,
        figure_id=item.figure_id,
        text=item.caption.text if item.caption else "",
    )


def reciprocal_rank_fusion(
    channels: Mapping[str, Sequence[RetrievalEvidence]],
    principal: Principal,
    *,
    weights: Mapping[str, float] | None = None,
    k: int = 60,
    limit: int = 10,
) -> list[FusedResult]:
    if k < 1 or limit < 1:
        raise ValueError("k et limit doivent être positifs.")
    weights = dict(weights) if weights is not None else dict.fromkeys(channels, 1.0)
    if set(weights) != set(channels) or any(
        not math.isfinite(w) or w < 0 for w in weights.values()
    ):
        raise ValueError("Poids finis positifs ou nuls requis pour chaque canal.")
    found = {}
    for channel, candidates in channels.items():
        seen, rank = set(), 0
        for item in candidates:
            if not set(item.allowed_groups).intersection(principal.groups) or item.key in seen:
                continue
            seen.add(item.key)
            if weights[channel] == 0:
                continue
            rank += 1
            if item.key in found:
                previous = found[item.key]
                if previous.evidence != item:
                    raise ValueError("Métadonnées contradictoires pour la même preuve.")
                ranks = {**previous.channel_ranks, channel: rank}
                score = previous.rrf_score + weights[channel] / (k + rank)
            else:
                ranks, score = {channel: rank}, weights[channel] / (k + rank)
            found[item.key] = FusedResult(evidence=item, rrf_score=score, channel_ranks=ranks)
    return sorted(found.values(), key=lambda hit: (-hit.rrf_score, hit.evidence.key))[:limit]


def rerank_text_slots(
    question: str,
    results: Sequence[FusedResult],
    principal: Principal,
    reranker: TextReranker | None = None,
    *,
    top_k: int = 10,
) -> list[FusedResult]:
    """Reclasse les seules preuves textuelles ; les images sans légende gardent leur place."""
    if not 1 <= top_k <= 50:
        raise ValueError("top_k entre 1 et 50.")
    authorized = [
        r for r in results if set(r.evidence.allowed_groups).intersection(principal.groups)
    ]
    if reranker is None:
        return authorized
    slots = [i for i, result in enumerate(authorized[:top_k]) if result.evidence.text.strip()]
    if not slots:
        return authorized
    try:
        scores = reranker.score(question, [authorized[i].evidence.text for i in slots])
    finally:
        reranker.unload()
    if len(scores) != len(slots) or any(not math.isfinite(s) for s in scores):
        raise ValueError("Scores de reranking invalides.")
    rescored = [
        authorized[i].model_copy(update={"rerank_score": score})
        for i, score in zip(slots, scores, strict=True)
    ]
    rescored.sort(key=lambda r: (-r.rerank_score, -r.rrf_score, r.evidence.key))
    for slot, result in zip(slots, rescored, strict=True):
        authorized[slot] = result
    return authorized


def search_multimodal(
    question: str,
    principal: Principal,
    text_retrieve: Callable[[str, Principal], Sequence[SearchHit]],
    visual: VisualSearchService,
    *,
    reranker: TextReranker | None = None,
) -> list[FusedResult]:
    # Le callback textuel doit terminer/décharger son encodeur avant de retourner.
    text = [text_evidence(hit) for hit in text_retrieve(question, principal)]
    images = [visual_evidence(hit) for hit in visual.search(question, principal, limit=10)]
    fused = reciprocal_rank_fusion({"text": text, "visual": images}, principal, limit=10)
    return rerank_text_slots(question, fused, principal, reranker)[:4]

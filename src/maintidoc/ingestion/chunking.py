"""Chunks par page, bornés par le tokenizer réel de BGE-M3."""

import json
from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

from maintidoc.ingestion.models import Chunk, DocumentMetadata, PageText


def document_id(
    content: bytes,
    metadata: DocumentMetadata,
    size: int,
    overlap: int,
    extracted_pages: list[PageText] | None = None,
    embedding_identity: dict | None = None,
) -> str:
    identity = {
        "sha256": sha256(content).hexdigest(),
        "metadata": metadata.model_dump(),
        "chunk_tokens": size,
        "overlap": overlap,
        "schema": 1,
        "extraction": [page.model_dump() for page in extracted_pages] if extracted_pages else None,
    }
    if embedding_identity is not None:
        identity["embedding"] = embedding_identity
    return sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def chunk_pages(
    pages: list[PageText],
    metadata: DocumentMetadata,
    doc_id: str,
    digest: str,
    tokenizer,
    size: int = 384,
    overlap: int = 64,
) -> list[Chunk]:
    if not 0 <= overlap < size:
        raise ValueError("Le chevauchement doit être inférieur à la taille des chunks.")
    result = []
    for page in pages:
        offsets = tokenizer(page.text, add_special_tokens=False, return_offsets_mapping=True)[
            "offset_mapping"
        ]
        offsets = [(a, b) for a, b in offsets if b > a]
        for index in range(0, len(offsets), size - overlap):
            window = offsets[index : index + size]
            if not window:
                continue
            start, end = window[0][0], window[-1][1]
            text = page.text[start:end]
            # Re-tokeniser la sous-chaîne : les tokens de bord peuvent changer.
            while len(tokenizer.encode(text, add_special_tokens=True)) > size + 8:
                end -= 1
                text = page.text[start:end]
            passage = str(uuid5(NAMESPACE_URL, f"{doc_id}:{page.page}:{start}:{end}"))
            result.append(
                Chunk(
                    passage_id=passage,
                    document_id=doc_id,
                    content_sha256=digest,
                    metadata=metadata,
                    page=page.page,
                    start=start,
                    end=end,
                    text=text,
                    extraction=page.extraction,
                )
            )
            if index + size >= len(offsets):
                break
    return result

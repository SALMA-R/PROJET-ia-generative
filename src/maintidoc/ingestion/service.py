"""Ingestion idempotente et conservation de l'original pour les citations."""

from hashlib import sha256

from maintidoc.api.schemas import IngestResponse
from maintidoc.core.errors import MaintiDocError
from maintidoc.ingestion.chunking import chunk_pages, document_id
from maintidoc.ingestion.pdf import extract_pdf
from maintidoc.security.auth import require_ingestion


def ingest(content, metadata, principal, settings, embeddings, index) -> IngestResponse:
    require_ingestion(principal, metadata.allowed_groups)
    pages, warnings = extract_pdf(content, settings)
    if settings.chunk_tokens + 8 > settings.embedding_max_tokens:
        raise MaintiDocError("chunk_tokens dépasse la limite d'embedding configurée.")
    doc_id = document_id(
        content,
        metadata,
        settings.chunk_tokens,
        settings.chunk_overlap,
        pages,
        {
            "model": settings.embedding_model,
            "revision": settings.embedding_revision,
            "profile": settings.profile,
        },
    )
    try:
        index.ensure()
        chunks = chunk_pages(
            pages,
            metadata,
            doc_id,
            sha256(content).hexdigest(),
            embeddings.tokenizer,
            settings.chunk_tokens,
            settings.chunk_overlap,
        )
        if not chunks:
            raise MaintiDocError("Aucun passage exploitable après découpage.")
        for chunk in chunks:
            chunk.embedding_model = settings.embedding_model
            chunk.embedding_revision = settings.embedding_revision
            chunk.profile = settings.profile
        encoder = getattr(embeddings, "encode_documents", embeddings.encode)
        vectors = encoder([chunk.text for chunk in chunks])
        directory = settings.data_dir / "raw/uploads"
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / f"{doc_id}.pdf"
        # L'original reste immuable. Aucune écriture à un chemin fourni par le client.
        try:
            with target.open("xb") as handle:
                handle.write(content)
        except FileExistsError:
            if sha256(target.read_bytes()).digest() != sha256(content).digest():
                raise MaintiDocError(
                    "L'original stocké ne correspond plus à son empreinte."
                ) from None
        index.upsert(chunks, vectors)
        return IngestResponse(document_id=doc_id, passages=len(chunks), warnings=warnings)
    finally:
        embeddings.unload()

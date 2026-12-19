"""Entrée web opt-in : routes VLM optionnelles et V1 montée intacte à la racine."""

from contextlib import asynccontextmanager
from hashlib import sha256

import pymupdf
from fastapi import FastAPI

from maintidoc.api.app import (
    app as text_app,
)
from maintidoc.api.app import current_user, get_services, known_error, service_error
from maintidoc.api.image_routes import image_router
from maintidoc.core.errors import MaintiDocError
from maintidoc.core.settings import Settings
from maintidoc.multimodal.clip_encoder import LocalClipEncoder
from maintidoc.multimodal.image_analysis import ImageAnalysisService, RetrievedSources
from maintidoc.multimodal.library import MultimodalContextRetriever, VisualLibrary
from maintidoc.multimodal.runtime import MultimodalOptions
from maintidoc.multimodal.visual_index import VisualIndex
from maintidoc.multimodal.visual_search import VisualSearchService
from maintidoc.multimodal.vlm import LocalVisionLanguageModel
from maintidoc.retrieval.client import create_qdrant_client
from maintidoc.training.reranker import OfflineReranker


def retrieved_text(question, user):
    services = get_services()
    result = services.rag.retrieve({"question": question, "groups": user.groups})
    verified = []
    for hit in result["hits"]:
        chunk = hit.chunk
        if not set(chunk.metadata.allowed_groups).intersection(user.groups):
            continue
        if len(chunk.document_id) != 64 or any(
            c not in "0123456789abcdef" for c in chunk.document_id
        ):
            continue
        path = services.settings.data_dir / "raw/uploads" / f"{chunk.document_id}.pdf"
        try:
            if path.stat().st_size > services.settings.max_pdf_bytes:
                continue
            content = path.read_bytes()
            if sha256(content).hexdigest() != chunk.content_sha256:
                continue
            with pymupdf.open(stream=content, filetype="pdf") as document:
                if not 1 <= chunk.page <= len(document):
                    continue
                text = document[chunk.page - 1].get_text("text")
                if " ".join(chunk.text.split()) not in " ".join(text.split()):
                    continue
            verified.append(hit)
        except (OSError, RuntimeError, ValueError):
            continue
    return RetrievedSources(texts=verified)


def create_app():
    settings = Settings()
    options = MultimodalOptions()
    encoder = LocalClipEncoder(options.clip_options())
    client = create_qdrant_client(settings, "visual")
    library = VisualLibrary(
        settings.data_dir / "processed/phase2",
        VisualSearchService(encoder, VisualIndex(client, encoder.space)),
        enabled=options.clip_enabled,
    )
    reranker = (
        OfflineReranker(
            options.reranker_cache,
            adapted=options.reranker_adapted,
            enabled=True,
            device=options.reranker_device,
        )
        if options.reranker_enabled
        else None
    )
    service = ImageAnalysisService(
        settings.data_dir / "private/photos",
        LocalVisionLanguageModel(),
        MultimodalContextRetriever(retrieved_text, library, reranker),
    )

    @asynccontextmanager
    async def lifespan(application):
        try:
            yield
        finally:
            client.close()

    application = FastAPI(
        title="MaintiDoc — module image optionnel", version="0.2.0-preview", lifespan=lifespan
    )
    application.add_exception_handler(MaintiDocError, known_error)
    application.state.image_service = service
    application.add_exception_handler(Exception, service_error)
    application.include_router(
        image_router(service, current_user, lambda: get_services().lock, library)
    )
    # Ce montage ne modifie pas text_app : son entrypoint V1 reste strictement inchangé.
    application.mount("/", text_app)
    return application


app = create_app()

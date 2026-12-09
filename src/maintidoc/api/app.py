"""API V1 : identité serveur, ingestion PDF, sources et questions documentaires."""

from functools import lru_cache
from hashlib import sha256
from threading import RLock
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError
from qdrant_client import QdrantClient

from maintidoc.api.schemas import Answer, DocumentInfo, Health, IngestResponse, Question
from maintidoc.core.errors import MaintiDocError, NotFound, Unavailable
from maintidoc.core.settings import Settings
from maintidoc.generation.ollama import OllamaEvidence, ollama_status
from maintidoc.generation.rag import RAGChain
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.ingestion.service import ingest
from maintidoc.retrieval.e5 import create_embeddings
from maintidoc.retrieval.qdrant import TextIndex
from maintidoc.security.auth import Principal, authenticate, require_ingestion

bearer = HTTPBearer(auto_error=False)


class Services:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.index = TextIndex(
            QdrantClient(url=settings.qdrant_url, timeout=10, check_compatibility=False),
            settings.qdrant_collection,
            settings.embedding_dimension,
        )
        self.embeddings = create_embeddings(settings)
        self.rag = RAGChain(self.index, self.embeddings, OllamaEvidence(settings), settings)
        self.lock = RLock()


@lru_cache
def get_services():
    return Services(Settings())


ServicesDep = Annotated[Services, Depends(get_services)]


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    services: ServicesDep,
) -> Principal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Jeton Bearer requis.", headers={"WWW-Authenticate": "Bearer"})
    return authenticate(credentials.credentials, services.settings.users_file)


UserDep = Annotated[Principal, Depends(current_user)]


app = FastAPI(title="MaintiDoc", version="0.1.0", description="RAG documentaire textuel V1")


@app.exception_handler(MaintiDocError)
async def known_error(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def service_error(request, exc):
    # Ne pas renvoyer chemins internes, contenu de documents ou secrets au client.
    return JSONResponse(
        status_code=503,
        content={"detail": "Service indisponible. Vérifier Qdrant et la configuration."},
    )


@app.get("/health", response_model=Health)
def health(services: ServicesDep):
    states = {
        "ollama": ollama_status(services.settings),
        (
            "e5_small" if services.settings.profile == "light" else "bge_m3"
        ): services.embeddings.cache_status(),
        "auth": "configured" if services.settings.users_file.is_file() else "missing",
    }
    try:
        services.index.client.get_collections()
        states["qdrant"] = "ok"
    except Exception:
        states["qdrant"] = "unavailable"
    return Health(
        status="ok"
        if all(v in {"ok", "cached", "configured"} for v in states.values())
        else "degraded",
        services=states,
        profile=services.settings.profile,
        embedding_model=services.settings.embedding_model,
        collection=services.settings.qdrant_collection,
    )


@app.get("/me", response_model=Principal)
def me(user: UserDep):
    return user


@app.get("/documents", response_model=list[DocumentInfo])
def documents(user: UserDep, services: ServicesDep):
    with services.lock:
        services.index.ensure()
        return services.index.documents(user.groups)


@app.post("/documents/ingest", response_model=IngestResponse)
def ingest_pdf(
    metadata: Annotated[str, Form(max_length=4000)],
    file: Annotated[UploadFile, File()],
    user: UserDep,
    services: ServicesDep,
):
    try:
        parsed = DocumentMetadata.model_validate_json(metadata)
    except ValidationError:
        raise HTTPException(422, "Métadonnées invalides.") from None
    require_ingestion(user, parsed.allowed_groups)
    content = file.file.read(services.settings.max_pdf_bytes + 1)
    with services.lock:
        return ingest(content, parsed, user, services.settings, services.embeddings, services.index)


@app.get("/documents/{doc_id}/file")
def source_pdf(doc_id: str, user: UserDep, services: ServicesDep):
    # doc_id n'est utilisé comme chemin qu'après correspondance dans l'index autorisé.
    if len(doc_id) != 64 or any(c not in "0123456789abcdef" for c in doc_id):
        raise NotFound("Document introuvable.")
    with services.lock:
        services.index.ensure()
        chunk = services.index.document(doc_id, user.groups)
        if chunk is None:
            raise NotFound("Document introuvable.")
        target = services.settings.data_dir / "raw/uploads" / f"{doc_id}.pdf"
        if not target.is_file():
            raise Unavailable("Original documentaire indisponible.")
        if sha256(target.read_bytes()).hexdigest() != chunk.content_sha256:
            raise Unavailable("L'intégrité du document source n'est plus vérifiée.")
        return FileResponse(
            target,
            media_type="application/pdf",
            filename=chunk.metadata.name,
            content_disposition_type="attachment",
        )


@app.post("/ask", response_model=Answer)
def ask(
    question: Question,
    user: UserDep,
    services: ServicesDep,
):
    with services.lock:
        return services.rag.invoke(question.question, user.groups)

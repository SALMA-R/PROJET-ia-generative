"""Application complète, routes nouvelles puis applications V2/V1 conservées."""

from contextlib import asynccontextmanager
from threading import Event, Thread
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError
from sqlalchemy import text

from maintidoc.agents.workflow import AgentRequest, AgentWorkflow, ApprovalRequest
from maintidoc.api.app import get_services, known_error, service_error
from maintidoc.bots.telegram import main as telegram_polling
from maintidoc.bots.telegram import telegram_status
from maintidoc.core.application import ApplicationOptions
from maintidoc.core.errors import MaintiDocError
from maintidoc.core.resources import available_memory_gib
from maintidoc.core.settings import Settings
from maintidoc.evaluation.summary import evaluation_summary
from maintidoc.ingestion.chunking import document_id
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.ingestion.pdf import extract_pdf
from maintidoc.ingestion.service import ingest
from maintidoc.mcp_server.client import MaintenanceMCP
from maintidoc.security.auth import authenticate, require_ingestion
from maintidoc.storage.catalog import DocumentCatalog
from maintidoc.storage.maintenance import MaintenanceStore
from maintidoc.storage.objects import ObjectStore

bearer = HTTPBearer(auto_error=False)


def identity(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise HTTPException(401, "Jeton Bearer requis.")
    token = credentials.credentials
    return authenticate(token, Settings().users_file), token


def create_app(store=None, workflow=None, auth_dependency=identity, mount_documents=True):
    options = ApplicationOptions()
    owns_store = store is None
    store = store or MaintenanceStore(options.database_url, options.approval_ttl_seconds)
    catalog = DocumentCatalog(store)
    objects = ObjectStore(options)

    @asynccontextmanager
    async def lifespan(application):
        stop_telegram = Event()
        telegram_thread = None
        if options.telegram_enable and options.telegram_token.get_secret_value():
            telegram_thread = Thread(
                target=telegram_polling,
                kwargs={"stop_event": stop_telegram},
                name="maintidoc-telegram",
                daemon=True,
            )
            telegram_thread.start()
        application.state.telegram_thread = telegram_thread
        try:
            yield
        finally:
            stop_telegram.set()
            if owns_store:
                store.engine.dispose()

    application = FastAPI(
        title="MaintiDoc — démonstration complète", version="0.4.0", lifespan=lifespan
    )
    application.add_exception_handler(MaintiDocError, known_error)
    application.add_exception_handler(Exception, service_error)

    @application.middleware("http")
    async def private_headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    image_application = None
    if mount_documents:
        from maintidoc.api.image_app import app as image_application

    def answer(question, user):
        services = get_services()
        with services.lock:
            return services.rag.invoke(question, user.groups).model_dump(mode="json")

    def image_answer(req, user):
        services = get_services()
        with services.lock:
            return image_application.state.image_service.analyze(
                req["question"], req["photo_id"], user
            ).model_dump(mode="json")

    def tools_factory(token):
        return MaintenanceMCP(token, options.database_url, Settings().users_file)

    agent = workflow or AgentWorkflow(store, tools_factory, answer, image_answer)
    user_dep = Annotated[tuple, Depends(auth_dependency)]

    @application.get("/maintenance/health")
    def health():
        with store.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": store.engine.dialect.name,
            "scope": "synthetic_equipment_only",
            "health_loads_models": False,
            "qdrant_mode": "local" if Settings().qdrant_local_path else "server",
        }

    @application.get("/maintenance/overview")
    def overview(user: user_dep):
        return store.overview(user[0], catalog)

    @application.get("/telegram/status")
    def bot_status():
        thread = getattr(application.state, "telegram_thread", None)
        return telegram_status(options, running=bool(thread and thread.is_alive()))

    @application.get("/equipment")
    def equipment(user: user_dep):
        return store.list_equipment(user[0])

    @application.get("/infrastructure/health")
    def infrastructure(user: user_dep):
        states = {"object_backend": options.object_backend}
        try:
            with store.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            states["database"] = "ok"
        except Exception:
            states["database"] = "unavailable"
        endpoints = {
            "ollama": Settings().ollama_base_url + "/api/tags",
        }
        settings = Settings()
        states["qdrant_mode"] = "local" if settings.qdrant_local_path else "server"
        if settings.qdrant_local_path:
            try:
                get_services().index.client.get_collections()
                states["qdrant"] = "ok"
            except Exception:
                states["qdrant"] = "unavailable"
        else:
            endpoints["qdrant"] = settings.qdrant_url + "/collections"
        if options.object_backend == "minio":
            scheme = "https" if options.minio_secure else "http"
            endpoints["minio"] = f"{scheme}://{options.minio_endpoint}/minio/health/live"
        with httpx.Client(timeout=2, trust_env=False) as client:
            for name, url in endpoints.items():
                try:
                    states[name] = "ok" if client.get(url).status_code == 200 else "degraded"
                except httpx.HTTPError:
                    states[name] = "unavailable"
        return states

    @application.get("/evaluation/summary")
    def evaluation(user: user_dep):
        return evaluation_summary()

    @application.get("/catalog/documents/{document_id}/passages")
    def indexed_passages(document_id: str, user: user_dep):
        """Passages pour annotation locale : même ACL que le PDF, aucun vecteur exposé."""
        catalog.get(document_id, user[0])
        services = get_services()
        with services.lock:
            services.index.ensure()
            chunks = services.index.passages(document_id, user[0].groups)
        return {
            "document_id": document_id,
            "collection": services.settings.qdrant_collection,
            "passages": [chunk.model_dump(mode="json") for chunk in chunks],
            "count": len(chunks),
        }

    @application.get("/catalog/documents/{document_id}/details")
    def document_details(document_id: str, user: user_dep):
        import pymupdf

        item = catalog.get(document_id, user[0])
        content = objects.get(item["object_key"])
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            pages = len(pdf)
        from hashlib import sha256

        from maintidoc.multimodal.extraction_models import ExtractionManifest
        from maintidoc.multimodal.runtime import MultimodalOptions

        figures = []
        digest = sha256(content).hexdigest()
        for path in (Settings().data_dir / "processed/phase2").glob("*/manifest.json"):
            try:
                if path.stat().st_size > 2_000_000:
                    continue
                manifest = ExtractionManifest.model_validate_json(path.read_text("utf-8"))
                if manifest.run_id != path.parent.name or manifest.source_pdf_sha256 != digest:
                    continue
                for figure in manifest.assets:
                    asset = figure.asset
                    if (
                        figure.method == "page_preview"
                        or not set(asset.metadata.allowed_groups).intersection(user[0].groups)
                        or not 1 <= asset.page <= pages
                    ):
                        continue
                    figures.append(
                        {
                            "figure_id": figure.figure_id,
                            "page": asset.page,
                            "document": asset.metadata.name,
                            "source_url": f"/multimodal/figures/{manifest.run_id}/{asset.asset_id}",
                        }
                    )
            except (OSError, ValueError, TypeError):
                continue
        return {
            "document_id": document_id,
            "pages": pages,
            "text_index": item.get("index_status", "unknown"),
            "visual_index": "unknown" if MultimodalOptions().clip_enabled else "disabled",
            "figures": figures,
            "figure_count": len(figures),
            "note": "Les originaux et figures sont consultés avec vos droits. "
            "L’extraction ne prouve pas l’indexation visuelle.",
        }

    @application.get("/system/resources")
    def resources(user: user_dep):
        settings = Settings()
        return {
            "memory_available_gib": available_memory_gib(),
            "profile": settings.profile,
            "llm_model": settings.llm_model,
            "qdrant_mode": "local" if settings.qdrant_local_path else "server",
            "embedding_model": settings.embedding_model,
            "model_min_free_gib": settings.model_min_free_gib,
        }

    @application.get("/equipment/{eid}/history")
    def history(eid: str, user: user_dep):
        return tools_factory(user[1]).call("get_equipment_history", {"equipment_id": eid})

    @application.get("/equipment/{eid}/tickets")
    def tickets(eid: str, user: user_dep):
        return tools_factory(user[1]).call("get_open_tickets", {"equipment_id": eid})

    @application.get("/agent/runs")
    def list_runs(user: user_dep):
        return store.list_flows(user[0])

    @application.post("/agent/runs", status_code=201)
    def start(body: AgentRequest, user: user_dep):
        return agent.start(body, user[0], user[1])

    @application.get("/agent/runs/{fid}")
    def get_run(fid: str, user: user_dep):
        return {"workflow_id": fid, **store.load_flow(fid, user[0])}

    @application.post("/agent/runs/{fid}/decision")
    def decide(fid: str, body: ApprovalRequest, user: user_dep):
        return agent.resume(fid, body, user[0], user[1])

    @application.get("/catalog/documents")
    def list_documents(user: user_dep):
        return catalog.list(user[0])

    @application.post("/catalog/ingest", status_code=201)
    def ingest_catalog(
        user: user_dep,
        metadata: Annotated[str, Form(max_length=4000)],
        file: Annotated[UploadFile, File()],
    ):
        try:
            parsed = DocumentMetadata.model_validate_json(metadata)
        except ValidationError:
            raise HTTPException(422, "Métadonnées invalides.") from None
        require_ingestion(user[0], parsed.allowed_groups)
        services = get_services()
        content = file.file.read(services.settings.max_pdf_bytes + 1)
        with services.lock:
            result = ingest(
                content, parsed, user[0], services.settings, services.embeddings, services.index
            )
            key = objects.put(content)
            catalog.put(result.document_id, parsed.model_dump(), key)
            return result

    @application.post("/catalog/prepare", status_code=201)
    def prepare_catalog(
        user: user_dep,
        metadata: Annotated[str, Form(max_length=4000)],
        file: Annotated[UploadFile, File()],
    ):
        """Préparation réelle et consultation d'un PDF, sans embeddings ni indexation."""
        try:
            parsed = DocumentMetadata.model_validate_json(metadata)
        except ValidationError:
            raise HTTPException(422, "Métadonnées invalides.") from None
        require_ingestion(user[0], parsed.allowed_groups)
        settings = Settings()
        content = file.file.read(settings.max_pdf_bytes + 1)
        pages, warnings = extract_pdf(content, settings)
        did = document_id(
            content,
            parsed,
            settings.chunk_tokens,
            settings.chunk_overlap,
            pages,
            {
                "model": settings.embedding_model,
                "revision": settings.embedding_revision,
                "profile": settings.profile,
            },
        )
        key = objects.put(content)
        catalog.put(did, parsed.model_dump(), key, index_status="prepared")
        return {
            "document_id": did,
            "index_status": "prepared",
            "pages_with_text": len(pages),
            "warnings": warnings,
        }

    @application.get("/catalog/documents/{document_id}/file")
    def source(document_id: str, user: user_dep):
        item = catalog.get(document_id, user[0])
        return Response(
            objects.get(item["object_key"]),
            media_type="application/pdf",
            headers={"Cache-Control": "no-store"},
        )

    if image_application:
        application.mount("/", image_application)
    application.state.store, application.state.agent = store, agent
    return application


app = create_app()

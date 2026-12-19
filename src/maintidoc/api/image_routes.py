"""Routes optionnelles ; aucune modification ni inclusion dans api.app V1."""

from collections.abc import Callable
from contextlib import nullcontext
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import Field, ValidationError, field_validator

from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.multimodal.image_analysis import ImageAnalysisService
from maintidoc.multimodal.library import VisualLibrary
from maintidoc.multimodal.photos import PhotoOptions, prepare_photo, read_photo
from maintidoc.multimodal.schemas import Contract
from maintidoc.multimodal.vlm_models import ImageAnalysisResponse, PhotoReceipt
from maintidoc.security.auth import Principal


class AnalyzePhotoRequest(Contract):
    photo_id: str = Field(min_length=36, max_length=36)
    question: str = Field(min_length=3, max_length=2000)

    @field_validator("question")
    @classmethod
    def meaningful(cls, value):
        if len(value.strip()) < 3:
            raise ValueError("Question trop courte.")
        return value


def image_router(
    service: ImageAnalysisService,
    current_user: Callable,
    operation_lock: Callable = nullcontext,
    library: VisualLibrary | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/multimodal", tags=["Analyse d'images optionnelle"])
    user_dep = Annotated[Principal, Depends(current_user)]

    @router.get("/capabilities")
    def capabilities(user: user_dep):
        return {
            "execution_mode": service.vlm.execution_mode,
            "reason": (
                "VLM désactivé par la configuration locale ; les poids visuels "
                "doivent être acquis avec autorisation et la RAM doit être suffisante."
                if service.vlm.execution_mode == "disabled"
                else "VLM configuré ; disponibilité et preuves contrôlées à chaque analyse."
            ),
            "minimum_free_gib": getattr(service.vlm, "minimum_free_gib", None),
            "cache_manifest_present": bool(
                getattr(service.vlm, "cache", None)
                and (service.vlm.cache / "cache-manifest.json").is_file()
            ),
            "model_id": service.vlm.model_id,
            "max_photo_bytes": PhotoOptions().max_bytes,
            "formats": ["image/jpeg", "image/png"],
            "visual_search_enabled": bool(library and library.enabled),
            "groups": user.groups,
            "can_ingest": user.can_ingest,
        }

    @router.post("/photos", response_model=PhotoReceipt, status_code=201)
    def upload_photo(
        user: user_dep,
        file: Annotated[UploadFile, File()],
    ):
        content = file.file.read(PhotoOptions().max_bytes + 1)
        with operation_lock():
            record = prepare_photo(
                content,
                file.filename or "",
                file.content_type or "",
                user,
                service.photo_root,
            )
        return PhotoReceipt.from_record(record)

    @router.get("/photos/{photo_id}")
    def get_photo(photo_id: str, user: user_dep):
        _, content = read_photo(service.photo_root, photo_id, user)
        return Response(
            content=content,
            media_type="image/png",
            headers={
                "Cache-Control": "no-store",
                "Content-Disposition": 'attachment; filename="photo.png"',
            },
        )

    @router.post("/analyze", response_model=ImageAnalysisResponse)
    def analyze(body: AnalyzePhotoRequest, user: user_dep):
        with operation_lock():
            return service.analyze(body.question, body.photo_id, user)

    if library is not None:

        @router.post("/documents", status_code=201)
        def prepare_document(
            user: user_dep,
            file: Annotated[UploadFile, File()],
            metadata: Annotated[str, Form(max_length=4000)],
            index_visual: Annotated[bool, Form()] = False,
        ):
            try:
                parsed = DocumentMetadata.model_validate_json(metadata)
            except ValidationError:
                raise HTTPException(422, "Métadonnées PDF invalides.") from None
            content = file.file.read(20 * 1024 * 1024 + 1)
            with operation_lock():
                return library.ingest(content, parsed, user, index=index_visual)

        @router.get("/figures/{run_id}/{asset_id}")
        def figure(run_id: str, asset_id: str, user: user_dep):
            return Response(
                library.figure(run_id, asset_id, user),
                media_type="image/png",
                headers={"Cache-Control": "no-store"},
            )

        @router.get("/visual-documents/{run_id}")
        def visual_pdf(run_id: str, user: user_dep):
            return Response(
                library.source_pdf(run_id, user),
                media_type="application/pdf",
                headers={
                    "Cache-Control": "no-store",
                    "Content-Disposition": 'attachment; filename="source.pdf"',
                },
            )

    return router

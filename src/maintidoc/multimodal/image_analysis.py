"""Question + photo + preuves autorisées : contrôle des références côté serveur."""

import base64
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

from pydantic import ValidationError

from maintidoc.core.errors import Unavailable
from maintidoc.ingestion.models import SearchHit
from maintidoc.multimodal.photos import read_photo
from maintidoc.multimodal.schemas import (
    Clarification,
    MultimodalAnswer,
    MultimodalCitation,
    Uncertainty,
    VisualObservation,
)
from maintidoc.multimodal.search_models import VisualResult
from maintidoc.multimodal.vlm_models import (
    AnalysisInput,
    AnalysisVLM,
    ContextInput,
    ImageAnalysisResponse,
    VLMProposal,
)
from maintidoc.security.auth import Principal


@dataclass(frozen=True)
class RetrievedSources:
    """Données du retriever serveur uniquement, jamais acceptées dans le JSON client."""

    texts: Sequence[SearchHit] = ()
    visuals: Sequence[VisualResult] = ()
    figure_pngs: dict[str, bytes] = field(default_factory=dict)


def _clarify(question: str, requested="document", reason="insufficient_evidence"):
    return MultimodalAnswer(
        status="clarification",
        answer="Les éléments disponibles ne permettent pas de conclure.",
        uncertainties=[
            Uncertainty(reason=reason, explanation="Une information complémentaire est nécessaire.")
        ],
        clarification=Clarification(question=question, requested=requested),
    )


def _unverified(message="La proposition n'a pas pu être étayée par les sources autorisées."):
    return MultimodalAnswer(
        status="unverified",
        answer=message,
        uncertainties=[Uncertainty(reason="insufficient_evidence", explanation=message)],
    )


def build_context(sources: RetrievedSources, user: Principal):
    contexts, citations = [], {}
    for hit in sources.texts:
        chunk = hit.chunk
        if not set(chunk.metadata.allowed_groups).intersection(user.groups):
            continue
        source_id = f"text:{chunk.document_id}:{chunk.passage_id}"
        if source_id in citations:
            continue
        text = chunk.text[:1200]
        contexts.append(ContextInput(source_id=source_id, modality="text", text=text))
        citations[source_id] = MultimodalCitation(
            number=1,
            asset_id=chunk.passage_id,
            document_id=chunk.document_id,
            document=chunk.metadata.name,
            version=chunk.metadata.version,
            page=chunk.page,
            modality="text",
            passage_id=chunk.passage_id,
            quote=text,
            source_url=f"/documents/{chunk.document_id}/file#page={chunk.page}",
        )
        if len(contexts) == 3:
            break  # Réserve au plus une place à une figure vérifiée.
    for hit in sources.visuals:
        item, asset = hit.prepared, hit.prepared.asset
        if not set(asset.metadata.allowed_groups).intersection(user.groups):
            continue
        if item.method == "page_preview" or not asset.document_id or not asset.page:
            continue
        image = sources.figure_pngs.get(asset.asset_id)
        if not image:
            continue  # Pas de preuve visuelle sans pixels disponibles et vérifiés.
        digest = sha256(image).hexdigest()
        if digest != item.prepared_sha256 or digest != asset.sha256 or len(image) > 8 * 1024 * 1024:
            raise ValueError("Figure source altérée.")
        source_id = f"image:{asset.document_id}:{asset.asset_id}"
        contexts.append(
            ContextInput(
                source_id=source_id,
                modality="image",
                text=item.caption.text[:1200] if item.caption else "",
                image_png_b64=base64.b64encode(image).decode("ascii"),
            )
        )
        citations[source_id] = MultimodalCitation(
            number=1,
            asset_id=asset.asset_id,
            document_id=asset.document_id,
            document=asset.metadata.name,
            version=asset.metadata.version,
            page=asset.page,
            modality="image",
            figure_id=item.figure_id,
            region=asset.region,
            source_url=f"/multimodal/figures/{hit.run_id}/{asset.asset_id}" if hit.run_id else None,
            pdf_url=f"/multimodal/visual-documents/{hit.run_id}" if hit.run_id else None,
        )
        break
    return contexts, citations


def validate_proposal(
    proposal: VLMProposal,
    request: AnalysisInput,
    registry: dict[str, MultimodalCitation],
    vlm: AnalysisVLM,
) -> MultimodalAnswer:
    if not proposal.image_readable:
        return _clarify(
            "Pouvez-vous fournir une photo plus nette ou une autre vue ?", "sharper_image", "blur"
        )
    if proposal.status != "answer":
        requested = (
            proposal.clarification.requested if proposal.clarification else "equipment_reference"
        )
        questions = {
            "equipment_reference": "Pouvez-vous préciser la référence de l'équipement ?",
            "sharper_image": "Pouvez-vous fournir une photo plus nette ?",
            "document": "Pouvez-vous fournir un document autorisé pertinent ?",
            "view": "Pouvez-vous fournir une autre vue de l'équipement ?",
            "question": "Pouvez-vous préciser l'information recherchée ?",
        }
        return _clarify(questions[requested], requested)
    if proposal.clarification or not proposal.evidence or re.search(r"\[\d+\]", proposal.answer):
        return _unverified()
    selected, quotes = {}, {}
    allowed_assets = {request.photo_id, *(c.asset_id for c in registry.values())}
    if any(
        u.asset_id is not None and u.asset_id not in allowed_assets for u in proposal.uncertainties
    ):
        return _unverified()
    contexts = {item.source_id: item for item in request.contexts}
    for evidence in proposal.evidence:
        if evidence.source_id not in registry or evidence.source_id in selected:
            return _unverified()
        template, context = registry[evidence.source_id], contexts[evidence.source_id]
        if template.modality == "text":
            if not evidence.quote or evidence.quote not in context.text:
                return _unverified()
            template = template.model_copy(update={"quote": evidence.quote})
            quotes[evidence.source_id] = evidence.quote
        elif evidence.quote is not None or not context.image_png_b64:
            return _unverified()
        else:
            quotes[evidence.source_id] = context.text
        selected[evidence.source_id] = template
    verdict = vlm.verify(request, proposal)
    used = verdict.used_source_ids
    if (
        not verdict.supported
        or not used
        or len(set(used)) != len(used)
        or not set(used).issubset(selected)
    ):
        return _unverified()
    # Les valeurs techniques de la réponse doivent aussi exister dans les preuves textuelles.
    numbers = set(re.findall(r"\d+(?:[.,]\d+)?", proposal.answer))
    proven = set(re.findall(r"\d+(?:[.,]\d+)?", " ".join(quotes[key] for key in used)))
    if not numbers.issubset(proven):
        return _unverified(
            "Une valeur de la réponse n'est pas présente dans les preuves sélectionnées."
        )
    citations = [selected[key].model_copy(update={"number": i}) for i, key in enumerate(used, 1)]
    return MultimodalAnswer(
        status="answered",
        answer=proposal.answer + "\n\n" + " ".join(f"[{c.number}]" for c in citations),
        citations=citations,
        observations=[
            VisualObservation(asset_id=request.photo_id, **o.model_dump())
            for o in proposal.observations
        ],
        uncertainties=proposal.uncertainties,
    )


class ImageAnalysisService:
    def __init__(
        self,
        photo_root: Path,
        vlm: AnalysisVLM,
        retrieve: Callable[[str, Principal], RetrievedSources],
    ):
        self.photo_root, self.vlm, self.retrieve = photo_root, vlm, retrieve

    def analyze(self, question: str, photo_id: str, user: Principal) -> ImageAnalysisResponse:
        if not 3 <= len(question.strip()) <= 2000:
            raise ValueError("Question entre 3 et 2000 caractères.")
        record, image = read_photo(self.photo_root, photo_id, user)
        structured_output_received = False
        try:
            if record.quality_flags:
                answer = _clarify(
                    "Pouvez-vous fournir une image plus grande et mieux exposée ?", "sharper_image"
                )
            else:
                self.vlm.ensure_available()  # Avant tout encodage documentaire éventuel.
                sources = self.retrieve(question, user)
                contexts, registry = build_context(sources, user)
                if not contexts:
                    answer = _clarify("Pouvez-vous fournir un document autorisé pertinent ?")
                else:
                    request = AnalysisInput(
                        question=question,
                        photo_id=photo_id,
                        photo_png_b64=base64.b64encode(image).decode("ascii"),
                        contexts=contexts,
                    )
                    proposal = self.vlm.propose(request)
                    structured_output_received = True
                    answer = validate_proposal(proposal, request, registry, self.vlm)
        except Unavailable:
            answer = MultimodalAnswer(
                status="unverified",
                answer="Analyse VLM indisponible ; aucun diagnostic établi.",
                uncertainties=[
                    Uncertainty(
                        reason="model_unavailable",
                        explanation="Vérifier activation, cache et ressources du modèle.",
                    )
                ],
            )
        except (ValueError, ValidationError, KeyError, TypeError):
            answer = _unverified()
        finally:
            self.vlm.unload()
        return ImageAnalysisResponse(
            photo_id=photo_id,
            execution_mode=self.vlm.execution_mode,
            model_id=self.vlm.model_id,
            structured_output_received=structured_output_received,
            analysis=answer,
        )

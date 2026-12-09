"""Images et VLM SIMULÉS ; aucun poids ni diagnostic réel."""

import io
from hashlib import sha256
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw

from maintidoc.ingestion.models import Chunk, DocumentMetadata, SearchHit
from maintidoc.multimodal.vlm_models import VLMProposal, VLMVerdict

QUOTE = "La pression nominale de la pompe fictive P-100 est de 4 bars."


def photo_bytes(size=(120, 80), flat=False, jpeg=False, orientation=None):
    image = Image.new("RGB", size, "white")
    if not flat:
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, size[0] // 2, size[1]), fill="navy")
        draw.line((0, 0, size[0] - 1, size[1] - 1), fill="red", width=5)
    output = io.BytesIO()
    options = {}
    if orientation:
        exif = Image.Exif()
        exif[274], exif[315] = orientation, "Private test metadata"
        options["exif"] = exif
    image.save(output, format="JPEG" if jpeg else "PNG", **options)
    return output.getvalue()


def demo_hit(group="pompes"):
    raw = Path("data/raw/demo/DEMO_pompe_P100.pdf").read_bytes()
    with pymupdf.open(stream=raw, filetype="pdf") as document:
        text = document[0].get_text("text").strip()
    return SearchHit(
        chunk=Chunk(
            passage_id="demo-passage",
            document_id=sha256(raw).hexdigest(),
            content_sha256=sha256(raw).hexdigest(),
            metadata=DocumentMetadata(
                name="DEMO_pompe_P100.pdf",
                version="1.0",
                equipment_family=group,
                allowed_groups=[group],
                synthetic=True,
            ),
            page=1,
            start=0,
            end=len(text),
            text=text,
            extraction="text",
        ),
        score=0.8,
    )


def source_id(hit):
    return f"text:{hit.chunk.document_id}:{hit.chunk.passage_id}"


class FakeVLM:
    execution_mode = "simulated"
    model_id = "SIMULATED-NO-MODEL"

    def __init__(self, proposal=None, verdict=None):
        hit = demo_hit()
        self.proposal = proposal or {
            "status": "answer",
            "image_readable": True,
            "answer": "Le manuel de démonstration indique une pression nominale de 4 bars.",
            "evidence": [{"source_id": source_id(hit), "quote": QUOTE}],
            "observations": [
                {"description": "Mire synthétique bicolore de test.", "certainty": "low"}
            ],
            "uncertainties": [
                {
                    "reason": "ambiguous_equipment",
                    "explanation": "Une mire ne permet pas d'identifier un équipement.",
                }
            ],
        }
        self.verdict = verdict or VLMVerdict(supported=True, used_source_ids=[source_id(hit)])
        self.requests, self.verifications, self.unloads = [], [], 0

    def ensure_available(self):
        pass

    def propose(self, request):
        self.requests.append(request)
        return VLMProposal.model_validate(self.proposal)

    def verify(self, request, proposal):
        self.verifications.append((request, proposal))
        return self.verdict

    def unload(self):
        self.unloads += 1

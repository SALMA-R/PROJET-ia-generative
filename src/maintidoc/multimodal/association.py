"""Association spatiale conservatrice ; aucun texte généré ni OCR implicite."""

import re
from collections.abc import Sequence
from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

import pymupdf

from maintidoc.ingestion.models import Chunk
from maintidoc.multimodal.extraction_models import TextAssociation
from maintidoc.multimodal.schemas import Region

CAPTION = re.compile(r"^\s*(?:fig(?:ure)?\.?|sch[ée]ma|photo(?:graphie)?)\s*\d+\b", re.I)


def normalized_region(rect: pymupdf.Rect, page_rect: pymupdf.Rect) -> Region:
    return Region(
        x0=max(0, (rect.x0 - page_rect.x0) / page_rect.width),
        y0=max(0, (rect.y0 - page_rect.y0) / page_rect.height),
        x1=min(1, (rect.x1 - page_rect.x0) / page_rect.width),
        y1=min(1, (rect.y1 - page_rect.y0) / page_rect.height),
    )


def associate_text(
    page: pymupdf.Page, regions: list[pymupdf.Rect], document_id: str, chunks: Sequence[Chunk]
) -> list[tuple[TextAssociation | None, list[TextAssociation]]]:
    # Géométrie non tournée, comme get_image_info / get_drawings.
    page_rect = page.rect * page.derotation_matrix
    blocks = [block for block in page.get_text("blocks", sort=True) if block[6] == 0]
    result = []
    counts = {}
    for rect in regions:
        nearby, captions = [], []
        for block in blocks:
            box, text = pymupdf.Rect(block[:4]) & page_rect, block[4].strip()
            if box.is_empty or not text or len(text) > 2000:
                continue
            overlap = max(0, min(rect.x1, box.x1) - max(rect.x0, box.x0))
            if overlap / min(rect.width, box.width) < 0.5:
                continue
            gap = max(box.y0 - rect.y1, rect.y0 - box.y1, 0)
            if gap > 48 or rect.intersects(box):
                continue
            identity = (
                f"{document_id}:{page.number + 1}:{tuple(box)}:{sha256(text.encode()).hexdigest()}"
            )
            clean = " ".join(text.split())
            passages = [
                chunk.passage_id
                for chunk in chunks
                if chunk.page == page.number + 1 and clean in " ".join(chunk.text.split())
            ]
            is_caption = bool(CAPTION.match(text))
            item = TextAssociation(
                text_block_id=str(uuid5(NAMESPACE_URL, identity)),
                text=text,
                region=normalized_region(box * page.rotation_matrix, page.rect),
                method="unique_caption_geometry" if is_caption else "nearby_geometry",
                passage_ids=passages,
            )
            if is_caption:
                captions.append(item)
                counts[item.text_block_id] = counts.get(item.text_block_id, 0) + 1
            else:
                nearby.append(item)
        result.append((captions[0] if len(captions) == 1 else None, nearby[:3]))
    # Une légende compatible avec deux figures est ambiguë : ne pas la choisir.
    return [
        (caption if caption and counts[caption.text_block_id] == 1 else None, nearby)
        for caption, nearby in result
    ]

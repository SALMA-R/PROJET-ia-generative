"""Photographies privées : formats décodés, limites, orientation et empreintes."""

import io
import re
import warnings
from hashlib import sha256
from pathlib import Path
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageOps, ImageStat, UnidentifiedImageError
from pydantic import Field

from maintidoc.core.errors import MaintiDocError, NotFound
from maintidoc.core.resources import require_model_memory
from maintidoc.multimodal.extraction import immutable_write
from maintidoc.multimodal.schemas import Contract
from maintidoc.security.auth import Principal


class PhotoOptions(Contract):
    max_bytes: int = Field(default=8 * 1024 * 1024, ge=1, le=8 * 1024 * 1024)
    max_native_pixels: int = Field(default=12_000_000, ge=1, le=12_000_000)
    max_side: int = Field(default=512, ge=64, le=512)


class PhotoRecord(Contract):
    photo_id: str
    owner: str
    original_format: Literal["JPEG", "PNG"]
    original_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    prepared_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    width: int = Field(ge=1)
    height: int = Field(ge=1)
    quality_flags: list[Literal["too_small", "low_contrast"]]
    preparation_version: Literal["photo-1"] = "photo-1"


def _directory(root: Path, photo_id: str, user: Principal) -> Path:
    if not re.fullmatch(r"[a-f0-9-]{36}", photo_id):
        raise NotFound("Photographie introuvable.")
    return root / sha256(user.name.encode()).hexdigest() / photo_id


def prepare_photo(
    data: bytes,
    filename: str,
    content_type: str,
    user: Principal,
    root: Path,
    options: PhotoOptions | None = None,
) -> PhotoRecord:
    options = options or PhotoOptions()
    if not re.fullmatch(r"[^/\\\x00-\x1f]{1,150}\.(?:png|jpe?g)", filename, re.I):
        raise MaintiDocError("Nom de photo invalide ; formats JPEG et PNG uniquement.")
    if not data or len(data) > options.max_bytes:
        raise MaintiDocError("Photo vide ou supérieure à la limite de 8 Mio.")
    require_model_memory(1.5)  # Préparation CPU légère, pas un chargement de modèle.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                format_name = source.format
                if format_name not in {"JPEG", "PNG"} or getattr(source, "n_frames", 1) != 1:
                    raise MaintiDocError("Image animée ou format non accepté.")
                if source.width * source.height > options.max_native_pixels:
                    raise MaintiDocError("Image native supérieure à 12 millions de pixels.")
                mime = "image/jpeg" if format_name == "JPEG" else "image/png"
                extension = Path(filename).suffix.lower()
                if content_type != mime or (format_name == "PNG") != (extension == ".png"):
                    raise MaintiDocError("Le format décodé ne correspond pas au type annoncé.")
                source.verify()
            with Image.open(io.BytesIO(data)) as source:
                source.load()
                oriented = ImageOps.exif_transpose(source).convert("RGBA")
                background = Image.new("RGBA", oriented.size, "white")
                background.alpha_composite(oriented)
                rgb = background.convert("RGB")
                rgb.thumbnail((options.max_side, options.max_side), Image.Resampling.LANCZOS)
                # Nouvel objet : aucune métadonnée EXIF, texte PNG ou profil personnel propagé.
                clean = Image.new("RGB", rgb.size)
                clean.paste(rgb)
                flags = []
                if min(clean.size) < 48:
                    flags.append("too_small")
                if ImageStat.Stat(clean.convert("L")).stddev[0] < 2:
                    flags.append("low_contrast")
                buffer = io.BytesIO()
                clean.save(buffer, format="PNG")
                prepared = buffer.getvalue()
                width, height = clean.size
    except MaintiDocError:
        raise
    except (
        OSError,
        ValueError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise MaintiDocError("Photographie illisible ou endommagée.") from exc
    original_hash = sha256(data).hexdigest()
    photo_id = str(
        uuid5(NAMESPACE_URL, f"photo-1:{user.name}:{original_hash}:{options.model_dump_json()}")
    )
    record = PhotoRecord(
        photo_id=photo_id,
        owner=user.name,
        original_format=format_name,
        original_sha256=original_hash,
        prepared_sha256=sha256(prepared).hexdigest(),
        width=width,
        height=height,
        quality_flags=flags,
    )
    directory = _directory(root, photo_id, user)
    immutable_write(directory / "original.bin", data)
    immutable_write(directory / "prepared.png", prepared)
    immutable_write(directory / "manifest.json", record.model_dump_json(indent=2).encode())
    return record


def read_photo(root: Path, photo_id: str, user: Principal) -> tuple[PhotoRecord, bytes]:
    directory = _directory(root, photo_id, user)
    try:
        record = PhotoRecord.model_validate_json((directory / "manifest.json").read_text("utf-8"))
        if record.owner != user.name or record.photo_id != photo_id:
            raise ValueError("Propriétaire différent.")
        with (directory / "prepared.png").open("rb") as handle:
            data = handle.read(8 * 1024 * 1024 + 1)
        if len(data) > 8 * 1024 * 1024:
            raise ValueError("Préparation trop grande.")
        if sha256(data).hexdigest() != record.prepared_sha256:
            raise ValueError("Empreinte différente.")
        return record, data
    except (OSError, ValueError) as exc:
        raise NotFound("Photographie introuvable ou intégrité non vérifiée.") from exc

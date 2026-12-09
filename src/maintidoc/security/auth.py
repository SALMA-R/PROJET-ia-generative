"""Jetons aléatoires de démonstration, groupes déterminés exclusivement côté serveur."""

import hmac
import json
from hashlib import sha256
from pathlib import Path

from pydantic import BaseModel, Field

from maintidoc.core.errors import Forbidden, Unavailable


class Principal(BaseModel):
    name: str
    groups: list[str] = Field(min_length=1)
    can_ingest: bool = False


def authenticate(token: str, users_file: Path) -> Principal:
    try:
        users = json.loads(users_file.read_text(encoding="utf-8"))
        digest = sha256(token.encode()).hexdigest()
        for user in users:
            if hmac.compare_digest(digest, user["token_sha256"]):
                return Principal.model_validate(user["principal"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Unavailable(
            "Authentification non configurée. Exécuter scripts/setup_demo.py."
        ) from exc
    raise Forbidden("Jeton invalide.")


def require_ingestion(principal: Principal, groups: list[str]) -> None:
    if not principal.can_ingest or not set(groups).issubset(principal.groups):
        raise Forbidden("Ingestion interdite pour ces groupes.")

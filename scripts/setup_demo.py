"""Créer des comptes locaux aléatoires sans écraser une configuration existante."""

import json
import secrets
from hashlib import sha256
from pathlib import Path

from maintidoc.core.settings import Settings


def main():
    settings = Settings()
    credentials = Path("artifacts/demo-credentials.json")
    if settings.users_file.exists() or credentials.exists():
        raise SystemExit("Configuration ou identifiants déjà présents : aucun écrasement.")
    accounts = [
        ("responsable_pompes", ["pompes"], True),
        ("technicien_pompes", ["pompes"], False),
        ("responsable_compresseurs", ["compresseurs"], True),
    ]
    users, tokens = [], {}
    for name, groups, can_ingest in accounts:
        token = secrets.token_urlsafe(32)
        users.append(
            {
                "token_sha256": sha256(token.encode()).hexdigest(),
                "principal": {"name": name, "groups": groups, "can_ingest": can_ingest},
            }
        )
        tokens[name] = token
    settings.users_file.parent.mkdir(parents=True, exist_ok=True)
    credentials.parent.mkdir(parents=True, exist_ok=True)
    with settings.users_file.open("x", encoding="utf-8") as handle:
        json.dump(users, handle, indent=2)
    with credentials.open("x", encoding="utf-8") as handle:
        json.dump(tokens, handle, indent=2)
    print("Comptes créés. Jetons privés : artifacts/demo-credentials.json (ne pas partager).")


if __name__ == "__main__":
    main()

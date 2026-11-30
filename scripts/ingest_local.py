"""Envoyer via l'API un PDF situé sous data/raw, avec les mêmes contrôles d'accès."""

import argparse
import getpass
import json
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--group", required=True)
    parser.add_argument("--family", required=True)
    parser.add_argument("--version", default="1.0")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    path = args.pdf.resolve()
    if not path.is_relative_to(Path("data/raw").resolve()):
        raise SystemExit("Le PDF doit se trouver sous data/raw.")
    metadata = {
        "name": path.name,
        "version": args.version,
        "equipment_family": args.family,
        "allowed_groups": [args.group],
        "synthetic": args.synthetic,
    }
    token = getpass.getpass("Jeton d'ingestion : ")
    with path.open("rb") as handle, httpx.Client(timeout=300, trust_env=False) as client:
        response = client.post(
            args.api.rstrip("/") + "/documents/ingest",
            headers={"Authorization": f"Bearer {token}"},
            data={"metadata": json.dumps(metadata)},
            files={"file": (path.name, handle, "application/pdf")},
        )
    response.raise_for_status()
    print(response.json())


if __name__ == "__main__":
    main()

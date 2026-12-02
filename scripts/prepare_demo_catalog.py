"""Préparer les deux manuels SYNTHÉTIQUES existants via l'API, sans modèle ni index."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8003")
    args = parser.parse_args()
    if urlsplit(args.api).hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Cette démonstration exige une API locale.")
    credentials = json.loads(
        Path("artifacts/demo-credentials.json").read_text(encoding="utf-8-sig")
    )
    items = json.loads(Path("data/raw/demo/manifest.json").read_text(encoding="utf-8-sig"))
    for item in items:
        path = Path(item["file"]).resolve()
        if not path.is_relative_to(Path("data/raw/demo").resolve()):
            raise SystemExit("Manuel de démonstration en dehors de son répertoire.")
        metadata = item["metadata"]
        if metadata.get("synthetic") is not True:
            raise SystemExit("Seuls les manuels synthétiques sont acceptés.")
        account = "responsable_" + metadata["allowed_groups"][0]
        with (
            path.open("rb") as f,
            httpx.Client(base_url=args.api, timeout=60, trust_env=False) as client,
        ):
            response = client.post(
                "/catalog/prepare",
                headers={"Authorization": "Bearer " + credentials[account]},
                data={"metadata": json.dumps(metadata)},
                files={"file": (path.name, f, "application/pdf")},
            )
        if response.status_code != 201:
            raise SystemExit(
                f"Préparation refusée ({response.status_code}) ; vérifier API et droits."
            )
        print(f"{path.name} : PDF préparé et consultable, sans indexation IA.")


if __name__ == "__main__":
    main()

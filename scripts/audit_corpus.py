"""Inventaire local des PDF de maintenance, sans modèle ni publication de fichiers privés."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import pymupdf


def inventory(root):
    seen = {}
    for path in sorted((root / "data/raw").rglob("*.pdf")):
        if path.stat().st_size > 20 * 1024 * 1024:
            continue
        content = path.read_bytes()
        digest = sha256(content).hexdigest()
        if digest in seen:
            seen[digest]["copies"].append(path.relative_to(root).as_posix())
            continue
        try:
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                pages = len(pdf)
        except (ValueError, RuntimeError):
            continue
        seen[digest] = {
            "sha256": digest,
            "file": path.relative_to(root).as_posix(),
            "pages": pages,
            "copies": [],
        }
    return {
        "unique_documents": len(seen),
        "target_minimum": 30,
        "target_maximum": 50,
        "documents": list(seen.values()),
        "note": "Inventaire hors filtrage de compte ; provenance et autorisations à vérifier.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/private/corpus-inventory.json"))
    args = parser.parse_args()
    root = Path.cwd().resolve()
    if not args.output.resolve().is_relative_to(root / "data/private"):
        parser.error("L’inventaire nominatif doit rester dans data/private/.")
    result = inventory(root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), "utf-8")
    print(f"{result['unique_documents']} PDF de maintenance uniques ; cible : 30 à 50.")
    print("Le détail privé n’est pas publié ; les PDF du professeur sont exclus du corpus.")


if __name__ == "__main__":
    main()

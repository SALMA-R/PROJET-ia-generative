"""Valider des annotations fournies, puis écrire une nouvelle version partitionnée."""

import argparse
import json
from pathlib import Path

from maintidoc.training.triplets import read_triplets, write_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--split-by", choices=["document", "family"], default="document")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--allow-small", action="store_true", help="Préparation pilote uniquement")
    parser.add_argument(
        "--allow-synthetic", action="store_true", help="Fixtures explicitement synthétiques"
    )
    args = parser.parse_args()
    try:
        result = write_dataset(
            read_triplets(args.input),
            args.output,
            mode=args.split_by,
            seed=args.seed,
            allow_small=args.allow_small,
            allow_synthetic=args.allow_synthetic,
        )
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Préparation interrompue : {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

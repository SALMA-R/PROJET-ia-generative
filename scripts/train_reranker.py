"""Dry-run par défaut ; --execute est obligatoire pour tout entraînement ultérieur."""

import argparse
import json
from pathlib import Path

from maintidoc.core.errors import MaintiDocError
from maintidoc.training.reranker import TrainingOptions, train


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=TrainingOptions().cache)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        result = train(
            args.dataset,
            args.output,
            TrainingOptions(cache=args.cache, epochs=args.epochs, device=args.device),
            execute=args.execute,
        )
    except (OSError, ValueError, MaintiDocError) as exc:
        parser.exit(2, f"Entraînement non lancé : {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Évaluer des classements enregistrés, ou comparer les modèles locaux après accord."""

import argparse
import json
from pathlib import Path

from maintidoc.core.errors import MaintiDocError
from maintidoc.evaluation.ranking import (
    RankingBenchmark,
    assert_test_is_held_out,
    compare_configurations,
    evaluate_comparison,
)
from maintidoc.training.reranker import OfflineReranker, file_sha256, verify_cache
from maintidoc.training.tracking import track_comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--rankings", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--original-cache", type=Path)
    parser.add_argument("--adapted-cache", type=Path)
    parser.add_argument("--allow-inference", action="store_true")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument(
        "--dataset", type=Path, help="Corpus partitionné pour contrôler le test tenu à l'écart"
    )
    parser.add_argument("--track", action="store_true", help="Journaliser localement dans MLflow")
    args = parser.parse_args()
    try:
        benchmark = RankingBenchmark.model_validate_json(args.benchmark.read_text("utf-8"))
        if args.output.exists():
            raise ValueError("Rapport existant ; choisir un nouveau nom.")
        if args.dataset:
            assert_test_is_held_out(benchmark, args.dataset)
        elif not benchmark.synthetic:
            raise ValueError("Fournir --dataset pour vérifier l'indépendance du test réel.")
        if args.rankings:
            runs = json.loads(args.rankings.read_text("utf-8"))
            if set(runs) != {"without_reranker", "original", "adapted"}:
                raise ValueError("Trois configurations exactement sont attendues.")
            if benchmark.pool_origin != "retrieval":
                raise ValueError("Ordre de recherche gelé requis pour la comparaison.")
            result = evaluate_comparison(benchmark, runs)
            result["ranking_source"] = "provided_rankings_not_model_authenticated"
        elif args.allow_inference and args.original_cache and args.adapted_cache:
            if args.dataset:
                checkpoint = verify_cache(args.adapted_cache, adapted=True)
                if checkpoint.get("dataset_sha256") != file_sha256(args.dataset / "manifest.json"):
                    raise ValueError(
                        "Le checkpoint adapté ne correspond pas au corpus partitionné déclaré."
                    )
            result = compare_configurations(
                benchmark,
                OfflineReranker(args.original_cache, enabled=True, device=args.device),
                OfflineReranker(args.adapted_cache, adapted=True, enabled=True, device=args.device),
            )
            result["ranking_source"] = "local_models"
        else:
            raise ValueError(
                "Fournir --rankings, ou des caches locaux avec --allow-inference explicite."
            )
        from hashlib import sha256

        result.update(
            {
                "benchmark_sha256": sha256(args.benchmark.read_bytes()).hexdigest(),
                "synthetic": benchmark.synthetic,
                "pool_origin": benchmark.pool_origin,
                "held_out_checked": bool(args.dataset),
                "models_executed": bool(args.allow_inference and not args.rankings),
                "sample_size": len(benchmark.queries),
            }
        )
        if args.track:
            track_comparison(result, "sqlite:///artifacts/mlflow-reranker.db")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
    except (OSError, ValueError, RuntimeError, MaintiDocError, ImportError) as exc:
        parser.exit(2, f"Évaluation interrompue : {exc}\n")


if __name__ == "__main__":
    main()

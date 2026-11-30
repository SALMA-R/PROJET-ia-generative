"""Fixtures synthétiques et classements jouets ; aucun modèle/entraînement réel."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError

from maintidoc.core.errors import Unavailable
from maintidoc.evaluation.ranking import (
    RankingBenchmark,
    assert_test_is_held_out,
    benchmark_from_triplets,
    compare_configurations,
    evaluate_rankings,
    mrr_at_k,
    ndcg_at_k,
)
from maintidoc.training.reranker import OfflineReranker, TrainingOptions, train, verify_cache
from maintidoc.training.tracking import track_comparison, tracked_run
from maintidoc.training.triplets import (
    Passage,
    VerifiedTriplet,
    load_dataset,
    partition_triplets,
    validate_rows,
    write_dataset,
)


def passage(index, positive=True):
    return Passage(
        passage_id=f"p-{index}-{'pos' if positive else 'neg'}",
        text=f"Passage SYNTHETIQUE {index} {'pertinent' if positive else 'hors sujet'}.",
        document_id=f"doc-{index}",
        document_group=f"manual-{index}",
        document=f"SYNTHETIC_{index}.pdf",
        version="test-1",
        page=1,
        equipment_family=f"family-{index}",
        allowed_groups=("test",),
        source_sha256=sha256(str(index).encode()).hexdigest(),
    )


def triplet(index):
    return VerifiedTriplet(
        example_id=f"e-{index}",
        query_id=f"q-{index}",
        question=f"Question synthétique {index} ?",
        question_document_ids=(f"doc-{index}",),
        query_groups=("test",),
        positive=passage(index),
        hard_negative=passage(index, False),
        negative_rationale="Négatif difficile synthétique pour tester les contrats uniquement.",
        annotator="SIMULATED-annotator",
        reviewer="SIMULATED-reviewer",
        verified=True,
        synthetic=True,
        source_permission="Synthetic fixture only",
    )


def benchmark():
    positive, negative, secret = passage(1), passage(1, False), passage(2)
    secret = secret.model_copy(update={"allowed_groups": ("private",)})
    return RankingBenchmark.model_validate(
        {
            "pool_origin": "retrieval",
            "synthetic": True,
            "corpus": {p.passage_id: p for p in (positive, negative, secret)},
            "queries": [
                {
                    "query_id": "q-1",
                    "question": "Question de test ?",
                    "query_groups": ["test"],
                    "retrieved_ids": [secret.passage_id, negative.passage_id, positive.passage_id],
                    "judgments": {
                        positive.passage_id: 3,
                        negative.passage_id: 0,
                        secret.passage_id: 3,
                    },
                }
            ],
        }
    )


class DatasetTests(unittest.TestCase):
    def test_triplet_acl_review_and_distinct_passages(self):
        row = triplet(1)
        for changes in (
            {"reviewer": row.annotator},
            {"hard_negative": row.positive},
            {"query_groups": ("other",)},
            {"question": "   "},
        ):
            with self.assertRaises(ValidationError):
                VerifiedTriplet.model_validate({**row.model_dump(), **changes})

    def test_requires_verified_non_synthetic_and_no_duplicates(self):
        row = triplet(1)
        with self.assertRaises(ValueError):
            validate_rows([row])
        with self.assertRaises(ValueError):
            validate_rows([row, row], allow_synthetic=True)
        with self.assertRaises(ValueError):
            validate_rows([row.model_copy(update={"verified": False})], allow_synthetic=True)

    def test_partition_deterministic_independent_of_input_order(self):
        rows = [triplet(i) for i in range(12)]
        first, second = partition_triplets(rows), partition_triplets(list(reversed(rows)))
        self.assertEqual(
            {k: {r.example_id for r in v} for k, v in first.items()},
            {k: {r.example_id for r in v} for k, v in second.items()},
        )
        self.assertTrue(all(first.values()))
        self.assertEqual(sum(map(len, first.values())), 12)

    def test_versions_same_family_and_exact_duplicates_stay_together(self):
        rows = [triplet(i) for i in range(8)]
        linked = rows[1].model_copy(
            update={
                "positive": rows[1].positive.model_copy(
                    update={"document_group": rows[0].positive.document_group}
                )
            }
        )
        rows[1] = linked
        for mode in ("document", "family"):
            splits = partition_triplets(rows, mode)
            locations = {r.example_id: split for split, part in splits.items() for r in part}
            self.assertEqual(locations["e-0"], locations["e-1"])
        rows = [triplet(i) for i in range(8)]
        rows[1] = rows[1].model_copy(update={"question": rows[0].question.swapcase()})
        locations = {
            r.example_id: key for key, part in partition_triplets(rows).items() for r in part
        }
        self.assertEqual(locations["e-0"], locations["e-1"])

    def test_too_few_groups_refused(self):
        with self.assertRaises(ValueError):
            partition_triplets([triplet(1), triplet(2)])

    def test_family_and_text_duplicate_edges(self):
        for mode, changes in (
            ("family", {"equipment_family": "family-0"}),
            ("document", {"text": passage(0).text.upper()}),
        ):
            rows = [triplet(i) for i in range(8)]
            rows[1] = rows[1].model_copy(
                update={"positive": rows[1].positive.model_copy(update=changes)}
            )
            locations = {
                r.example_id: name
                for name, part in partition_triplets(rows, mode).items()
                for r in part
            }
            self.assertEqual(locations["e-0"], locations["e-1"])

    def test_roundtrip_integrity_no_overwrite_and_training_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "version"
            rows = [triplet(i) for i in range(12)]
            write_dataset(rows, output, allow_small=True, allow_synthetic=True)
            manifest, splits = load_dataset(output)
            self.assertEqual(manifest["examples"], 12)
            self.assertEqual(sum(map(len, splits.values())), 12)
            with self.assertRaises(ValueError):
                load_dataset(output, for_training=True)
            with self.assertRaises(ValueError):
                write_dataset(rows, output, allow_small=True, allow_synthetic=True)
            (output / "train.jsonl").write_text("tampered", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_dataset(output)

    def test_held_out_test_checked(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "version"
            write_dataset(
                [triplet(i) for i in range(12)], path, allow_small=True, allow_synthetic=True
            )
            _, splits = load_dataset(path)
            held = benchmark_from_triplets(splits["test"])
            assert_test_is_held_out(held, path)
            self.assertGreater(len(held.queries), 1)
            with self.assertRaises(ValueError):
                assert_test_is_held_out(held.model_copy(update={"queries": held.queries[:1]}), path)
            with self.assertRaises(ValueError):
                assert_test_is_held_out(benchmark_from_triplets(splits["train"]), path)


class MetricsTests(unittest.TestCase):
    def test_known_values_and_cutoffs(self):
        qrels = {"a": 3, "b": 2, "c": 0}
        ideal = 7 + 3 / math.log2(3)
        self.assertAlmostEqual(ndcg_at_k(["b", "a", "c"], qrels), (3 + 7 / math.log2(3)) / ideal)
        self.assertEqual(mrr_at_k(["c", "a", "b"], qrels), 0.5)
        self.assertEqual(ndcg_at_k(["a", "b"], qrels), 1.0)
        self.assertEqual(mrr_at_k(["x"] * 10 + ["a"], qrels), 0.5)  # Déduplication avant rang.
        self.assertEqual(mrr_at_k([f"x{i}" for i in range(10)] + ["a"], qrels), 0)
        self.assertLess(ndcg_at_k(["b"], qrels), 1)  # IDCG inclut a non retrouvé.

    def test_empty_unknown_duplicate_and_invalid_grades(self):
        self.assertEqual(ndcg_at_k([], {}), 0)
        self.assertEqual(mrr_at_k([], {}), 0)
        self.assertEqual(mrr_at_k(["unknown", "a", "a"], {"a": 3}), 0.5)
        self.assertEqual(ndcg_at_k(["a", "a"], {"a": 3}), 1)
        for grades in ({"a": True}, {"a": -1}, {"a": 4}):
            with self.assertRaises(ValueError):
                ndcg_at_k(["a"], grades)

    def test_three_configurations_and_acl_before_scoring(self):
        base = benchmark()
        original, adapted = Mock(), Mock()
        original.score.return_value = [0.1, 0.9]
        adapted.score.return_value = [0.2, 0.8]
        report = compare_configurations(base, original, adapted)
        self.assertEqual(set(report["metrics"]), {"without_reranker", "original", "adapted"})
        self.assertEqual(report["metrics"]["without_reranker"]["mrr@10"], 0.5)
        self.assertEqual(report["metrics"]["original"]["mrr@10"], 1)
        self.assertEqual(len(original.score.call_args.args[1]), 2)
        original.unload.assert_called_once()
        adapted.unload.assert_called_once()

    def test_fixed_pool_and_unanswerable_exclusion(self):
        base = benchmark()
        with self.assertRaises(ValueError):
            evaluate_rankings(base, {"q-1": ["p-1-pos"]})
        query = base.queries[0].model_copy(update={"judgments": {"p-1-pos": 0, "p-1-neg": 0}})
        result = evaluate_rankings(
            base.model_copy(update={"queries": [query]}), {"q-1": ["p-1-neg", "p-1-pos"]}
        )
        self.assertIsNone(result["ndcg@5"])
        self.assertEqual(result["excluded_unanswerable_queries"], 1)

    def test_annotation_order_cannot_be_baseline(self):
        with self.assertRaises(ValueError):
            compare_configurations(benchmark_from_triplets([triplet(1)]), Mock(), Mock())


class ExecutionGuardsTests(unittest.TestCase):
    def test_dry_run_never_starts_worker(self):
        with (
            tempfile.TemporaryDirectory() as temporary,
            patch("maintidoc.training.reranker.run_worker") as worker,
        ):
            path = Path(temporary)
            report = train(path / "missing", path / "output", TrainingOptions())
            self.assertEqual(report["mode"], "dry_run_no_model_no_training")
            self.assertTrue(report["blockers"])
            self.assertFalse((path / "output").exists())
            worker.assert_not_called()

    def test_disabled_reranker_never_starts_worker(self):
        with patch("maintidoc.training.reranker.run_worker") as worker:
            with self.assertRaises(Unavailable):
                OfflineReranker(Path("absent")).score("Question ?", ["Passage"])
            worker.assert_not_called()

    def test_cache_inventory_and_corruption(self):
        from maintidoc.training.reranker import MODEL, REVISION

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            files = {"config.json": b"{}", "model.safetensors": b"SYNTHETIC-NOT-WEIGHTS"}
            for name, data in files.items():
                (path / name).write_bytes(data)
            manifest = {
                "model_id": MODEL,
                "revision": REVISION,
                "kind": "original",
                "files": {name: sha256(data).hexdigest() for name, data in files.items()},
            }
            (path / "cache-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            verify_cache(path)
            (path / "model.safetensors").write_bytes(b"tampered")
            with self.assertRaises(Unavailable):
                verify_cache(path)

    def test_mlflow_calls_are_simulated_and_names_are_valid(self):
        client = Mock()
        client.start_run.return_value.__enter__ = Mock(return_value=Mock())
        client.start_run.return_value.__exit__ = Mock(return_value=False)
        with tracked_run("sqlite:///artifacts/test.db", {"seed": 42}, client=client):
            pass
        client.log_params.assert_called_once_with({"seed": 42})
        report = {
            "benchmark_sha256": "a" * 64,
            "synthetic": True,
            "metrics": {"original": {"ndcg@5": 1, "mrr@10": 1, "judgment_coverage": 1}},
        }
        track_comparison(report, "sqlite:///artifacts/test.db", client=client)
        client.log_metric.assert_any_call("original_ndcg_at_5", 1)
        with self.assertRaises(ValueError):
            with tracked_run("https://remote.invalid", {}, client=client):
                pass

    def test_cli_help_does_not_train(self):
        for script in ("prepare_reranker_data.py", "train_reranker.py", "evaluate_reranker.py"):
            result = subprocess.run(
                [sys.executable, str(Path("scripts") / script), "--help"], capture_output=True
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_preparation_and_saved_ranking_evaluation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            annotations, version = root / "synthetic.jsonl", root / "version"
            annotations.write_text(
                "".join(triplet(i).model_dump_json() + "\n" for i in range(12)), encoding="utf-8"
            )
            prepared = subprocess.run(
                [
                    sys.executable,
                    "scripts/prepare_reranker_data.py",
                    "--input",
                    str(annotations),
                    "--output",
                    str(version),
                    "--allow-small",
                    "--allow-synthetic",
                ],
                capture_output=True,
            )
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            self.assertEqual(load_dataset(version)[0]["examples"], 12)
            path = root / "benchmark.json"
            path.write_text(benchmark().model_dump_json(), encoding="utf-8")
            ranks = {
                name: {"q-1": ["p-1-neg", "p-1-pos"]}
                for name in ("without_reranker", "original", "adapted")
            }
            ranking_path = root / "rankings.json"
            ranking_path.write_text(json.dumps(ranks), encoding="utf-8")
            output = root / "SYNTHETIC_ONLY.json"
            result = subprocess.run(
                [
                    sys.executable,
                    "scripts/evaluate_reranker.py",
                    "--benchmark",
                    str(path),
                    "--rankings",
                    str(ranking_path),
                    "--output",
                    str(output),
                ],
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(output.read_text("utf-8"))["synthetic"])


if __name__ == "__main__":
    unittest.main()

"""Aucune métrique artificielle ne doit apparaître comme expérience réelle."""

import json
from types import SimpleNamespace

import pytest

from maintidoc.core.hardware import worker_device
from maintidoc.evaluation.summary import evaluation_summary


def test_missing_experiments_are_not_zero_metrics(tmp_path):
    data = evaluation_summary(tmp_path)
    assert data["comparison_evaluated"] is False
    assert all(row["ndcg@5"] is None and row["mrr@10"] is None for row in data["configurations"])
    assert data["tests"]["passed"] is None


@pytest.mark.parametrize(
    "synthetic, source, held_out",
    [
        (True, "local_models", True),
        (False, "provided_rankings_not_model_authenticated", True),
        (False, "local_models", False),
    ],
)
def test_unverified_or_synthetic_comparisons_not_published(tmp_path, synthetic, source, held_out):
    root = tmp_path / "artifacts/evaluation"
    root.mkdir(parents=True)
    (root / "reranker-comparison.json").write_text(
        json.dumps(
            {
                "synthetic": synthetic,
                "ranking_source": source,
                "held_out_checked": held_out,
                "models_executed": True,
                "metrics": {
                    k: {"ndcg@5": 1.0, "mrr@10": 1.0}
                    for k in ["without_reranker", "original", "adapted"]
                },
            }
        ),
        "utf-8",
    )
    data = evaluation_summary(tmp_path)
    assert not data["comparison_evaluated"]
    assert all(row["ndcg@5"] is None for row in data["configurations"])


def test_cpu_selection_never_queries_cuda():
    assert worker_device(None, "cpu") == "cpu"


@pytest.mark.parametrize("available, free", [(False, 20), (True, 1)])
def test_gpu_unavailable_or_small_never_falls_back_to_cpu(available, free):
    torch = SimpleNamespace(
        cuda=SimpleNamespace(
            is_available=lambda: available, mem_get_info=lambda: (free * 1024**3, 24 * 1024**3)
        )
    )
    with pytest.raises(RuntimeError):
        worker_device(torch, "cuda", minimum_vram_gib=3)

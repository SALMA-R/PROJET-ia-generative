"""Lecture de résultats locaux ; absence et simulation ne deviennent jamais des métriques."""

import json
from pathlib import Path


def read_json(path):
    try:
        if path.stat().st_size > 2_000_000:
            return {}
        value = json.loads(path.read_text("utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def evaluation_summary(root=Path(".")):
    tests = read_json(root / "evaluation/latest-validation.json")
    comparison = read_json(root / "artifacts/evaluation/reranker-comparison.json")
    eligible = (
        comparison.get("ranking_source") == "local_models"
        and comparison.get("synthetic") is False
        and comparison.get("held_out_checked") is True
        and comparison.get("models_executed") is True
    )
    configurations = []
    values = comparison.get("metrics", {}) if eligible else {}
    for key, title in [
        ("without_reranker", "Sans reranker"),
        ("original", "Reranker initial"),
        ("adapted", "Reranker adapté"),
    ]:
        metrics = values.get(key, {})

        def number(name, metrics=metrics):
            value = metrics.get(name)
            return value if type(value) in (int, float) and 0 <= value <= 1 else None

        configurations.append(
            {"configuration": title, "ndcg@5": number("ndcg@5"), "mrr@10": number("mrr@10")}
        )
    counts = {
        k: tests.get(k) if type(tests.get(k)) is int and tests[k] >= 0 else None
        for k in ("passed", "failed", "skipped", "subtests_passed")
    }
    scenarios = read_json(root / "evaluation/scenarios_template.json").get("scenarios")
    reviewed = (
        sum(
            isinstance(row, dict) and row.get("reviewed") is True and bool(row.get("reviewer"))
            for row in scenarios
        )
        if isinstance(scenarios, list)
        else None
    )
    return {
        "tests": counts,
        "tests_date": tests.get("date"),
        "configurations": configurations,
        "comparison_evaluated": eligible
        and all(x["ndcg@5"] is not None and x["mrr@10"] is not None for x in configurations),
        "scenario_target": 150,
        "scenario_reviewed": reviewed,
        "citation_support_rate": None,
        "latency_p50": None,
        "latency_p95": None,
        "note": "Non évalué tant qu’un benchmark revu et les trois modèles réels "
        "ne sont pas exécutés.",
    }

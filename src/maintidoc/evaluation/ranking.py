"""Métriques de classement et comparaison sur un pool fixe, sans modèle importé."""

import math
from collections.abc import Mapping, Sequence
from hashlib import sha256
from typing import Annotated, Literal

from pydantic import Field, model_validator

from maintidoc.multimodal.schemas import Contract
from maintidoc.training.triplets import Passage

Grade = Annotated[int, Field(ge=0, le=3, strict=True)]


def _judgments(qrels):
    if any(type(g) is not int or not 0 <= g <= 3 for g in qrels.values()):
        raise ValueError("Grades entiers entre 0 et 3 requis.")


def ndcg_at_k(ranking: Sequence[str], qrels: Mapping[str, int], k=5) -> float:
    if k < 1:
        raise ValueError("k doit être positif.")
    _judgments(qrels)
    unique = list(dict.fromkeys(ranking))[:k]
    dcg = sum((2 ** qrels.get(key, 0) - 1) / math.log2(i + 2) for i, key in enumerate(unique))
    ideal = sum(
        (2**g - 1) / math.log2(i + 2)
        for i, g in enumerate(sorted(qrels.values(), reverse=True)[:k])
    )
    return dcg / ideal if ideal else 0.0


def mrr_at_k(ranking: Sequence[str], qrels: Mapping[str, int], k=10, relevant_min=2) -> float:
    if k < 1 or relevant_min not in (1, 2, 3):
        raise ValueError("Paramètres de rang ou de pertinence invalides.")
    _judgments(qrels)
    for rank, key in enumerate(list(dict.fromkeys(ranking))[:k], 1):
        if qrels.get(key, 0) >= relevant_min:
            return 1 / rank
    return 0.0


class BenchmarkQuery(Contract):
    query_id: str
    question: str
    query_groups: tuple[str, ...] = Field(min_length=1)
    retrieved_ids: list[str]
    judgments: dict[str, Grade]


class RankingBenchmark(Contract):
    pool_origin: Literal["retrieval", "annotation"]
    synthetic: bool
    corpus: dict[str, Passage]
    queries: list[BenchmarkQuery] = Field(min_length=1)

    @model_validator(mode="after")
    def references(self):
        if any(key != p.passage_id for key, p in self.corpus.items()):
            raise ValueError("Identité de passage incohérente.")
        if len({q.query_id for q in self.queries}) != len(self.queries):
            raise ValueError("Question dupliquée dans le benchmark.")
        for query in self.queries:
            if len(set(query.retrieved_ids)) != len(query.retrieved_ids):
                raise ValueError("Le pool de candidats ne doit pas contenir de doublons.")
            if not set(query.retrieved_ids).union(query.judgments).issubset(self.corpus):
                raise ValueError("Passage inconnu dans le benchmark.")
        return self


def authorized_query(benchmark: RankingBenchmark, query: BenchmarkQuery):
    permitted = {
        key
        for key, p in benchmark.corpus.items()
        if set(p.allowed_groups).intersection(query.query_groups)
    }
    return [key for key in query.retrieved_ids if key in permitted], {
        key: grade for key, grade in query.judgments.items() if key in permitted
    }


def benchmark_from_triplets(rows) -> RankingBenchmark:
    corpus, queries = {}, {}
    for row in rows:
        q = queries.setdefault(
            row.query_id,
            {
                "query_id": row.query_id,
                "question": row.question,
                "query_groups": row.query_groups,
                "retrieved_ids": [],
                "judgments": {},
            },
        )
        for passage, grade in ((row.positive, 3), (row.hard_negative, 0)):
            corpus[passage.passage_id] = passage
            if passage.passage_id not in q["retrieved_ids"]:
                q["retrieved_ids"].append(passage.passage_id)
            q["judgments"][passage.passage_id] = grade
    # L'ordre positif/négatif de ces triplets est annotatif, pas une baseline de recherche.
    for query in queries.values():
        query["retrieved_ids"].sort(
            key=lambda key: sha256(f"{query['query_id']}:{key}".encode()).hexdigest()
        )
    return RankingBenchmark(
        pool_origin="annotation",
        synthetic=any(r.synthetic for r in rows),
        corpus=corpus,
        queries=list(queries.values()),
    )


def evaluate_rankings(benchmark: RankingBenchmark, rankings: Mapping[str, Sequence[str]]) -> dict:
    if set(rankings) != {q.query_id for q in benchmark.queries}:
        raise ValueError("Toutes les questions du benchmark doivent être évaluées.")
    rows, excluded, judged, retrieved, short = [], 0, 0, 0, 0
    for query in benchmark.queries:
        pool, qrels = authorized_query(benchmark, query)
        ranking = list(rankings[query.query_id])
        if len(ranking) != len(set(ranking)) or set(ranking) != set(pool):
            raise ValueError("Chaque classement doit préserver exactement le pool autorisé.")
        short += len(pool) < 10
        judged += sum(key in qrels for key in pool)
        retrieved += len(pool)
        if not any(g >= 2 for g in qrels.values()):
            excluded += 1
            continue
        rows.append(
            {
                "query_id": query.query_id,
                "ndcg@5": ndcg_at_k(ranking, qrels, 5),
                "mrr@10": mrr_at_k(ranking, qrels, 10),
            }
        )
    return {
        "ndcg@5": sum(r["ndcg@5"] for r in rows) / len(rows) if rows else None,
        "mrr@10": sum(r["mrr@10"] for r in rows) / len(rows) if rows else None,
        "answerable_queries": len(rows),
        "excluded_unanswerable_queries": excluded,
        "judgment_coverage": judged / retrieved if retrieved else None,
        "queries_with_less_than_10_candidates": short,
        "per_query": rows,
    }


def compare_configurations(benchmark: RankingBenchmark, original, adapted) -> dict:
    """Scorers injectés ; les deux chargements réels peuvent être séquentiels/éphémères."""
    if benchmark.pool_origin != "retrieval":
        raise ValueError(
            "La baseline exige un ordre de recherche gelé, pas l'ordre des annotations."
        )
    runs = {name: {} for name in ("without_reranker", "original", "adapted")}
    for query in benchmark.queries:
        pool, _ = authorized_query(benchmark, query)
        runs["without_reranker"][query.query_id] = pool
    for name, scorer in (("original", original), ("adapted", adapted)):
        try:
            for query in benchmark.queries:
                pool = runs["without_reranker"][query.query_id]
                scores = (
                    scorer.score(query.question, [benchmark.corpus[key].text for key in pool])
                    if pool
                    else []
                )
                if len(scores) != len(pool) or any(not math.isfinite(s) for s in scores):
                    raise ValueError("Scores de reranking invalides.")
                # En cas d'égalité, conserver le rang initial.
                order = sorted(range(len(pool)), key=lambda i: (-scores[i], i))
                runs[name][query.query_id] = [pool[i] for i in order]
        finally:
            scorer.unload()
    return evaluate_comparison(benchmark, runs)


def evaluate_comparison(benchmark: RankingBenchmark, runs) -> dict:
    if benchmark.pool_origin != "retrieval" or set(runs) != {
        "without_reranker",
        "original",
        "adapted",
    }:
        raise ValueError("Trois configurations sur un ordre de recherche gelé sont requises.")
    frozen = {q.query_id: authorized_query(benchmark, q)[0] for q in benchmark.queries}
    if runs["without_reranker"] != frozen:
        raise ValueError("La baseline sans reranker doit préserver l'ordre de recherche gelé.")
    return {
        "rankings": runs,
        "metrics": {name: evaluate_rankings(benchmark, run) for name, run in runs.items()},
    }


def assert_test_is_held_out(benchmark: RankingBenchmark, dataset):
    from maintidoc.training.triplets import load_dataset, normalize

    manifest, splits = load_dataset(dataset)
    if {q.query_id for q in benchmark.queries} != {r.query_id for r in splits["test"]}:
        raise ValueError("Le benchmark doit contenir uniquement des questions du test gelé.")
    expected = {r.query_id: (r.question, r.query_groups) for r in splits["test"]}
    if any((q.question, q.query_groups) != expected[q.query_id] for q in benchmark.queries):
        raise ValueError("Question ou rôle différent du test gelé.")
    forbidden = set()
    for row in [*splits["train"], *splits["validation"]]:
        for passage in (row.positive, row.hard_negative):
            forbidden.update(
                {
                    ("document", passage.document_id),
                    ("group", passage.document_group),
                    ("hash", passage.source_sha256),
                    ("text", normalize(passage.text)),
                }
            )
            if manifest["mode"] == "family":
                forbidden.add(("family", passage.equipment_family))
    for passage in benchmark.corpus.values():
        keys = {
            ("document", passage.document_id),
            ("group", passage.document_group),
            ("hash", passage.source_sha256),
            ("text", normalize(passage.text)),
        }
        if manifest["mode"] == "family":
            keys.add(("family", passage.equipment_family))
        if keys.intersection(forbidden):
            raise ValueError("Le corpus de test partage une source avec entraînement/validation.")

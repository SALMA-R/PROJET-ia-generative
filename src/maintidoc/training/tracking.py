"""Suivi local MLflow paresseux ; aucun run créé à l'import."""

from contextlib import contextmanager


@contextmanager
def tracked_run(uri, params, tags=None, *, client=None):
    if not uri.startswith("sqlite:///artifacts/") or ".." in uri:
        raise ValueError("URI SQLite locale sous artifacts requise.")
    if client is None:
        import mlflow

        client = mlflow
    client.set_tracking_uri(uri)
    client.set_experiment("MaintiDoc-reranker")
    with client.start_run() as run:
        client.log_params(params)
        client.set_tags(tags or {})
        yield client, run


def track_comparison(report, uri, *, client=None):
    with tracked_run(
        uri,
        {"benchmark_sha256": report["benchmark_sha256"]},
        {"stage": "comparison", "synthetic": str(report["synthetic"])},
        client=client,
    ) as (tracking, _):
        for configuration, metrics in report["metrics"].items():
            for name in ("ndcg@5", "mrr@10", "judgment_coverage"):
                if metrics[name] is not None:
                    tracking.log_metric(
                        f"{configuration}_{name.replace('@', '_at_')}", metrics[name]
                    )

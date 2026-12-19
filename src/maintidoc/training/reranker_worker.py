"""Calcul réel futur : jamais exécuté par les tests légers ou le dry-run."""

import json
import math
import os
import random
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


def main():
    if os.environ.get("HF_HUB_OFFLINE") != "1":
        raise RuntimeError("Le worker exige le mode hors ligne.")
    request = json.load(sys.stdin)
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    from maintidoc.core.hardware import worker_device
    from maintidoc.evaluation.ranking import (
        authorized_query,
        benchmark_from_triplets,
        evaluate_rankings,
    )
    from maintidoc.training.reranker import MODEL, REVISION, file_sha256
    from maintidoc.training.triplets import load_dataset

    options = request.get("options", {})
    device = worker_device(torch, options.get("device", "cpu"), minimum_vram_gib=3)
    seed = options.get("seed", 42)
    random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(options.get("threads", 2))
    tokenizer = AutoTokenizer.from_pretrained(
        request["cache"], local_files_only=True, trust_remote_code=False
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        request["cache"],
        local_files_only=True,
        trust_remote_code=False,
        use_safetensors=True,
    ).to(device)
    if model.config.num_labels != 1:
        raise ValueError("Le reranker doit produire un seul logit par paire.")
    max_length = options.get("max_length", 256)

    def inputs(question, texts):
        if len(tokenizer(question, add_special_tokens=True)["input_ids"]) > 64:
            raise ValueError("Question supérieure à 64 tokens ; reformuler avant entraînement.")
        return tokenizer(
            [question] * len(texts),
            texts,
            padding=True,
            truncation="only_second",
            max_length=max_length,
            return_tensors="pt",
        ).to(device)

    def scores(question, texts):
        model.eval()
        with torch.inference_mode():
            values = [model(**inputs(question, [text])).logits.reshape(-1).item() for text in texts]
        if any(not math.isfinite(value) for value in values):
            raise ValueError("Score non fini ; évaluation interrompue.")
        return values

    if request["action"] == "score":
        print(json.dumps({"scores": scores(request["question"], request["passages"])}))
        return
    if request["action"] != "train":
        raise ValueError("Action inconnue.")
    from maintidoc.training.tracking import tracked_run

    manifest, splits = load_dataset(Path(request["dataset"]), for_training=True)
    validation = benchmark_from_triplets(splits["validation"])
    output = Path(request["output"])
    output.mkdir(parents=True, exist_ok=False)
    dataset_hash = sha256((Path(request["dataset"]) / "manifest.json").read_bytes()).hexdigest()
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=options["learning_rate"], weight_decay=0.01
    )
    try:
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=3
        )
        code_revision = revision.stdout.strip() if revision.returncode == 0 else "unversioned"
    except (OSError, subprocess.TimeoutExpired):
        code_revision = "unversioned"
    best_score, best = -math.inf, None
    with tracked_run(
        options["mlflow_uri"],
        {
            "model": MODEL,
            "base_revision": REVISION,
            "dataset_sha256": dataset_hash,
            "loss": "pairwise_softplus_negative_minus_positive",
            "device": device,
            "epochs": options["epochs"],
            "learning_rate": options["learning_rate"],
            "accumulation_steps": options["accumulation_steps"],
            "max_length": max_length,
            "seed": seed,
            "code_revision": code_revision,
            "torch_version": str(torch.__version__),
            "weight_decay": 0.01,
            "train_examples": len(splits["train"]),
        },
        {"phase": "2", "test_split_used_for_selection": "false"},
    ) as (mlflow, run):
        accumulation = options["accumulation_steps"]
        for epoch in range(1, options["epochs"] + 1):
            records = list(splits["train"])
            random.Random(seed + epoch).shuffle(records)
            model.train()
            optimizer.zero_grad(set_to_none=True)
            total_loss = 0.0
            for i, row in enumerate(records):
                logits = model(
                    **inputs(row.question, [row.positive.text, row.hard_negative.text])
                ).logits.reshape(-1)
                loss = torch.nn.functional.softplus(logits[1] - logits[0])
                if not torch.isfinite(loss):
                    raise ValueError("Loss non finie ; entraînement interrompu.")
                # Normalisation correcte du dernier groupe d'accumulation incomplet.
                group_start = (i // accumulation) * accumulation
                divisor = min(accumulation, len(records) - group_start)
                (loss / divisor).backward()
                total_loss += loss.detach().item()
                if (i + 1) % accumulation == 0 or i + 1 == len(records):
                    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                    optimizer.step()
                    optimizer.zero_grad(set_to_none=True)
            rankings = {}
            for query in validation.queries:
                pool, _ = authorized_query(validation, query)
                predicted = scores(query.question, [validation.corpus[key].text for key in pool])
                rankings[query.query_id] = [
                    pool[i] for i in sorted(range(len(pool)), key=lambda i: (-predicted[i], i))
                ]
            metrics = evaluate_rankings(validation, rankings)
            mlflow.log_metrics(
                {
                    "train_pairwise_loss": total_loss / len(records),
                    "validation_ndcg_at_5": metrics["ndcg@5"],
                    "validation_mrr_at_10": metrics["mrr@10"],
                },
                step=epoch,
            )
            checkpoint = output / f"epoch-{epoch}"
            checkpoint.mkdir()
            model.save_pretrained(checkpoint, safe_serialization=True)
            tokenizer.save_pretrained(checkpoint)
            files = {
                p.relative_to(checkpoint).as_posix(): file_sha256(p)
                for p in checkpoint.rglob("*")
                if p.is_file()
            }
            cache_manifest = {
                "model_id": MODEL,
                "revision": REVISION,
                "kind": "adapted",
                "files": files,
                "dataset_sha256": dataset_hash,
                "epoch": epoch,
                "mlflow_run_id": run.info.run_id,
            }
            (checkpoint / "cache-manifest.json").write_text(
                json.dumps(cache_manifest, indent=2), encoding="utf-8"
            )
            (output / f"validation-epoch-{epoch}.json").write_text(
                json.dumps(metrics, indent=2), encoding="utf-8"
            )
            if metrics["ndcg@5"] > best_score:
                best_score, best = metrics["ndcg@5"], str(checkpoint)
        summary = {
            "selected_checkpoint": best,
            "validation_ndcg_at_5": best_score,
            "selection_split": "validation",
            "test_evaluated": False,
            "mlflow_run_id": run.info.run_id,
            "dataset_manifest": manifest,
        }
        (output / "selection.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        mlflow.log_artifact(str(output / "selection.json"))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

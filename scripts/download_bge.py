"""Téléchargement de poids uniquement sur commande explicite de l'utilisatrice."""

import argparse
import json

from maintidoc.core.settings import Settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit(
            "BGE-M3 : environ 2,3 Go de poids et plusieurs Go de RAM. "
            "Relancer avec --confirm après avoir libéré de la mémoire."
        )
    from huggingface_hub import list_repo_files, snapshot_download

    settings = Settings()
    revision = "5617a9f61b028005a4858fdac845db406aefb181"
    files = list_repo_files(settings.embedding_model, revision=revision)
    # Cette révision de BGE-M3 distribue pytorch_model.bin, pas model.safetensors.
    weights = "model.safetensors" if "model.safetensors" in files else "pytorch_model.bin"
    if weights not in files:
        raise SystemExit("Poids attendus absents du dépôt ; téléchargement interrompu.")
    snapshot_download(
        repo_id=settings.embedding_model,
        revision=revision,
        local_dir=settings.embedding_cache,
        allow_patterns=[
            "*.json",
            "*.txt",
            "*.model",
            weights,
            "1_Pooling/*",
            "modules.json",
        ],
    )
    (settings.embedding_cache / "maintidoc-model.json").write_text(
        json.dumps(
            {
                "model": settings.embedding_model,
                "revision": revision,
                "weights": weights,
            }
        ),
        encoding="utf-8",
    )
    from maintidoc.retrieval.embeddings import BGEEmbeddings

    if BGEEmbeddings(settings).cache_status() != "cached":
        raise SystemExit("Cache incomplet après téléchargement : poids ou tokenizer absent.")
    print("Cache BGE-M3 préparé (poids et tokenizer présents). Aucun modèle chargé.")


if __name__ == "__main__":
    main()

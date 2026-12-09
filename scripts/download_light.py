"""Préparer les deux modèles légers, séquentiellement et sans inférence."""

import argparse
import json
import subprocess

from maintidoc.core.settings import Settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("Prévoir environ 1,46 Go de poids. --confirm autorise ce téléchargement.")
    from huggingface_hub import snapshot_download

    settings = Settings(_env_file=None, profile="light")
    snapshot_download(
        settings.embedding_model,
        revision=settings.embedding_revision,
        local_dir=settings.embedding_cache,
        max_workers=1,
        allow_patterns=["*.json", "*.txt", "*.model", "model.safetensors", "1_Pooling/*"],
    )
    (settings.embedding_cache / "maintidoc-model.json").write_text(
        json.dumps({"model": settings.embedding_model, "revision": settings.embedding_revision}),
        encoding="utf-8",
    )
    subprocess.run(["ollama", "pull", "qwen2.5:1.5b"], check=True)
    print("Modèles légers préparés. Aucun modèle chargé pour inférence.")


if __name__ == "__main__":
    main()

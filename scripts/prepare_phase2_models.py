"""PLAN par défaut ; acquisition future explicitement autorisée, révisions officielles figées."""

import argparse
import fnmatch
import json
import shutil
from pathlib import Path

from maintidoc.multimodal.clip_encoder import IMAGE_MODEL, TEXT_MODEL, ClipOptions
from maintidoc.multimodal.vlm import TARGETS
from maintidoc.training.reranker import MODEL, REVISION, file_sha256


def main():
    clip = ClipOptions()
    choices = {
        "clip-text": (TEXT_MODEL, clip.text_revision, str(clip.text_cache)),
        "clip-image": (IMAGE_MODEL, clip.image_revision, str(clip.image_cache)),
        "reranker": (MODEL, REVISION, "models/mmarco-minilm-reranker"),
        **{"vlm-" + k: v[:3] for k, v in TARGETS.items()},
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=choices, required=True)
    parser.add_argument(
        "--execute", action="store_true", help="Uniquement après accord de téléchargement"
    )
    args = parser.parse_args()
    model, revision, directory = choices[args.target]
    plan = {
        "model_id": model,
        "revision": revision,
        "cache": directory,
        "mode": "download_requested" if args.execute else "plan_no_download",
    }
    print(json.dumps(plan, indent=2))
    if not args.execute:
        return
    destination = Path(directory)
    if destination.exists() and any(destination.iterdir()):
        parser.error("Cache non vide conservé : aucun remplacement automatique.")
    from huggingface_hub import snapshot_download

    patterns = ["*.json", "*.safetensors", "*.txt", "*.model", "*.vocab", "*.merges", "*.jinja"]
    source = Path(snapshot_download(repo_id=model, revision=revision, allow_patterns=patterns))
    destination.mkdir(parents=True, exist_ok=True)
    files = {}
    for path in source.rglob("*"):
        if not path.is_file() or not any(
            fnmatch.fnmatch(path.name, pattern) for pattern in patterns
        ):
            continue
        relative = path.relative_to(source).as_posix()
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        files[relative] = file_sha256(target)
    manifest = {"model_id": model, "revision": revision, "files": files}
    if args.target == "reranker":
        manifest["kind"] = "original"
    (destination / "cache-manifest.json").write_text(json.dumps(manifest, indent=2), "utf-8")
    print("Acquisition terminée ; cache et compatibilité à vérifier avant toute inférence.")


if __name__ == "__main__":
    main()

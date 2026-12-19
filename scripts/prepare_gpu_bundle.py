"""Archive de code autorisé seulement : aucun secret, PDF privé, poids ou dépôt Git."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def files_for_bundle(root):
    selected = []
    for directory in ["src", "scripts", "tests", "requirements", "configs/prompts"]:
        for file in (root / directory).rglob("*"):
            if file.is_file() and file.suffix in {".py", ".ps1", ".txt", ".json", ".css", ".svg"}:
                if "__pycache__" not in file.parts and not file.is_symlink():
                    selected.append(file)
    selected += [root / "pyproject.toml", root / "README.md"]
    return sorted(selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/maintidoc-gpu-code.zip"))
    args = parser.parse_args()
    root = Path.cwd().resolve()
    if not args.output.resolve().is_relative_to(root / "artifacts"):
        parser.error("Conserver l’archive locale dans artifacts/.")
    if args.output.exists():
        parser.error("Archive existante conservée ; choisir un nouveau nom.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    files = files_for_bundle(root)
    with ZipFile(args.output, "w", ZIP_DEFLATED) as archive:
        hashes = {}
        for file in files:
            name = file.relative_to(root).as_posix()
            archive.write(file, name)
            hashes[name] = sha256(file.read_bytes()).hexdigest()
        archive.writestr("bundle-manifest.json", json.dumps(hashes, indent=2))
    print(f"Archive locale préparée : {len(files)} fichiers ; aucun transfert externe.")


if __name__ == "__main__":
    main()

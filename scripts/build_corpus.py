"""Constitue 40 PDF synthétiques sans modèle et sans écrasement."""

from pathlib import Path

from maintidoc.corpus.build import build

if __name__ == "__main__":
    result = build(Path.cwd())
    print(f"{len(result['documents'])} PDF disponibles ; originaux existants conservés.")

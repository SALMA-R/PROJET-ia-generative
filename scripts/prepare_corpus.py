"""Extrait réellement textes, tableaux et objets visuels, sans poids IA."""

from pathlib import Path

from maintidoc.corpus.validation import prepare

if __name__ == "__main__":
    report = prepare(Path.cwd())
    print({k: v for k, v in report.items() if k not in {"documents", "layout_issues"}})
    if report["layout_issues"]:
        raise SystemExit("Débordement détecté ; consulter extraction-report.json.")

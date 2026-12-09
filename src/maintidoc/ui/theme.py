"""Style local de MaintiDoc ; aucune police ni ressource distante."""

from pathlib import Path


def inject_css():
    return (Path(__file__).parent / "assets/theme.css").read_text(encoding="utf-8")

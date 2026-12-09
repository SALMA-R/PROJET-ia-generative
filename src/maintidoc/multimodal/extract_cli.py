"""Extraction locale authentifiée des deux manuels de démonstration, sans modèle."""

import argparse
import json
from pathlib import Path

from maintidoc.core.errors import MaintiDocError
from maintidoc.core.settings import Settings
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.multimodal.extraction import extract_visuals
from maintidoc.multimodal.extraction_models import ExtractionOptions
from maintidoc.security.auth import authenticate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", required=True)
    parser.add_argument("--page-previews", action="store_true")
    args = parser.parse_args()
    settings = Settings()
    directory = settings.data_dir / "processed/phase2"
    try:
        credentials = json.loads(
            Path("artifacts/demo-credentials.json").read_text(encoding="utf-8")
        )
        corpus = json.loads(
            (settings.data_dir / "raw/demo/manifest.json").read_text(encoding="utf-8")
        )
        summaries = []
        for sample in corpus:
            metadata = DocumentMetadata.model_validate(sample["metadata"])
            # Le jeton est vérifié dans la configuration serveur ; aucun groupe libre.
            account = {"pompes": "responsable_pompes", "compresseurs": "responsable_compresseurs"}[
                metadata.equipment_family
            ]
            principal = authenticate(credentials[account], settings.users_file)
            source = Path(sample["file"])
            if not source.resolve().is_relative_to((settings.data_dir / "raw/demo").resolve()):
                raise MaintiDocError(
                    "Le manifeste de démonstration désigne un chemin non autorisé."
                )
            if source.stat().st_size > ExtractionOptions().max_pdf_bytes:
                raise MaintiDocError("PDF de démonstration trop volumineux.")
            manifest = extract_visuals(
                source.read_bytes(),
                metadata,
                principal,
                directory,
                options=ExtractionOptions(page_previews=args.page_previews),
            )
            summaries.append(
                {
                    "document": metadata.name,
                    "pages": manifest.pages,
                    "visual_candidates": sum(a.method != "page_preview" for a in manifest.assets),
                    "page_previews": sum(a.method == "page_preview" for a in manifest.assets),
                    "manifest": str(directory / manifest.run_id / "manifest.json"),
                    "warnings": manifest.warnings,
                }
            )
        print(json.dumps(summaries, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, MaintiDocError) as exc:
        parser.exit(1, f"Extraction interrompue : {exc}\n")


if __name__ == "__main__":
    main()

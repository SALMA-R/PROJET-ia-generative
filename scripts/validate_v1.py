"""Validation légère des vrais services/PDF, sans chargement de modèle lourd."""

import json
from hashlib import sha256
from pathlib import Path

import httpx

from maintidoc.core.resources import available_memory_gib
from maintidoc.core.settings import Settings
from maintidoc.ingestion.chunking import chunk_pages, document_id
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.ingestion.pdf import extract_pdf
from maintidoc.retrieval.embeddings import BGEEmbeddings


def main():
    settings = Settings()
    embeddings = BGEEmbeddings(settings)
    report = {
        "memory_free_gib": available_memory_gib(),
        "cache_status": embeddings.cache_status(),
        "heavy_model_loaded": False,
        "pdfs": [],
        "http": {},
        "blocked": [],
    }
    manifest = json.loads(Path("data/raw/demo/manifest.json").read_text(encoding="utf-8"))
    for item in manifest:
        content = Path(item["file"]).read_bytes()
        metadata = DocumentMetadata.model_validate(item["metadata"])
        pages, warnings = extract_pdf(content, settings)
        doc_id = document_id(
            content, metadata, settings.chunk_tokens, settings.chunk_overlap, pages
        )
        try:
            chunks = chunk_pages(
                pages,
                metadata,
                doc_id,
                sha256(content).hexdigest(),
                embeddings.tokenizer,
                settings.chunk_tokens,
                settings.chunk_overlap,
            )
            for chunk in chunks:
                page = next(p for p in pages if p.page == chunk.page)
                assert chunk.text == page.text[chunk.start : chunk.end]
            details = {
                "passages": len(chunks),
                "pages_retained": [c.page for c in chunks],
                "token_counts": [len(embeddings.tokenizer.encode(c.text)) for c in chunks],
                "offsets_verified": True,
            }
        except Exception as exc:
            details = {"chunking_blocked": type(exc).__name__}
        report["pdfs"].append(
            {
                "file": metadata.name,
                "pages": len(pages),
                "groups": metadata.allowed_groups,
                "warnings": warnings,
                **details,
            }
        )
    embeddings.unload()
    credentials = json.loads(Path("artifacts/demo-credentials.json").read_text(encoding="utf-8"))
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=30, trust_env=False) as client:
        reader = {"Authorization": "Bearer " + credentials["technicien_pompes"]}
        for route in ("/health", "/documents", "/me"):
            result = client.get(route, headers=reader)
            report["http"][route] = {"status": result.status_code, "body": result.json()}
        report["http"]["without_token"] = {"status": client.get("/documents").status_code}
        question = {"question": "Quelle est la pression de la pompe P-100 ?"}
        # Une collection vide peut s'abstenir sans charger BGE ni Ollama.
        if report["http"]["/documents"]["body"] == []:
            result = client.post("/ask", headers=reader, json=question)
            report["http"]["no_authorized_documents"] = {
                "status": result.status_code,
                "body": result.json(),
            }
        item = manifest[0]
        owner = {"Authorization": "Bearer " + credentials["responsable_pompes"]}
        # Un appel sans poids démontre l'erreur explicite ; aucune inférence possible.
        if embeddings.cache_status() != "cached":
            with Path(item["file"]).open("rb") as handle:
                result = client.post(
                    "/documents/ingest",
                    headers=owner,
                    data={"metadata": json.dumps(item["metadata"])},
                    files={"file": (item["metadata"]["name"], handle)},
                )
            report["http"]["ingestion_without_weights"] = {
                "status": result.status_code,
                "body": result.json(),
            }
        forbidden = {**item["metadata"], "allowed_groups": ["compresseurs"]}
        with Path(item["file"]).open("rb") as handle:
            result = client.post(
                "/documents/ingest",
                headers=owner,
                data={"metadata": json.dumps(forbidden)},
                files={"file": (item["metadata"]["name"], handle)},
            )
        report["http"]["forbidden_ingestion"] = {"status": result.status_code}
    with httpx.Client(timeout=5, trust_env=False) as client:
        for name, url in (
            ("qdrant", settings.qdrant_url),
            ("ollama", settings.ollama_base_url + "/api/tags"),
            ("streamlit", "http://127.0.0.1:8501/_stcore/health"),
        ):
            try:
                result = client.get(url)
                report["http"][name] = {"status": result.status_code, "body": result.text[:3000]}
            except httpx.HTTPError as exc:
                report["http"][name] = {"unavailable": type(exc).__name__}
    if report["cache_status"] != "cached":
        report["blocked"].append("BGE-M3 weights missing")
    if (
        report["memory_free_gib"] is not None
        and report["memory_free_gib"] < settings.model_min_free_gib
    ):
        report["blocked"].append("Insufficient free RAM for model loading")
    try:
        models = json.loads(report["http"]["ollama"]["body"])["models"]
        if settings.llm_model not in {model["name"] for model in models}:
            report["blocked"].append("Configured Ollama model is not installed")
    except (ValueError, KeyError, TypeError):
        report["blocked"].append("Ollama model availability could not be checked")
    target = Path("docs/checks/validation-v1-runtime.json")
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

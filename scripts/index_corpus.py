"""Indexation séquentielle via FastAPI réel ; reprises sans duplication."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import httpx

from maintidoc.core.resources import available_memory_gib
from maintidoc.corpus.annotations import passage_for_review, proposals
from maintidoc.corpus.validation import read_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8003")
    args = parser.parse_args()
    root = Path.cwd()
    corpus = read_manifest(root)
    prep = json.loads((root / "data/processed/corpus-v1/extraction-report.json").read_text("utf-8"))
    prepared = {row["file"]: row for row in prep["documents"]}
    expected_chunks = {}
    for line in (root / "data/processed/corpus-v1/passages.jsonl").read_text("utf-8").splitlines():
        chunk = json.loads(line)
        expected_chunks.setdefault(chunk["document_id"], []).append(chunk)
    credentials = json.loads((root / "artifacts/demo-credentials.json").read_text("utf-8"))
    output = root / "artifacts/corpus"
    output.mkdir(exist_ok=True, parents=True)
    report = {"documents": [], "completed": False, "model_downloads": False, "acl": []}
    indexed, rich = {}, []
    with httpx.Client(base_url=args.api, timeout=300, trust_env=False) as client:
        for row in corpus["documents"]:
            family = row["metadata"]["equipment_family"]
            headers = {"Authorization": "Bearer " + credentials["responsable_" + family]}
            path = root / row["file"]
            did = prepared[row["file"]]["document_id"]
            docs = client.get("/documents", headers=headers)
            docs.raise_for_status()
            catalog = client.get("/catalog/documents", headers=headers)
            catalog.raise_for_status()
            reused = any(d["document_id"] == did for d in docs.json()) and any(
                d["document_id"] == did and d["index_status"] == "indexed" for d in catalog.json()
            )
            if not reused:
                free = available_memory_gib()
                if free is None or free < 2.2:
                    raise RuntimeError(
                        f"RAM insuffisante ({free} Gio) ; reprise possible sans perte."
                    )
                response = client.post(
                    "/catalog/ingest",
                    headers=headers,
                    data={"metadata": json.dumps(row["metadata"])},
                    files={"file": (path.name, path.read_bytes(), "application/pdf")},
                )
                response.raise_for_status()
                assert response.json()["document_id"] == did, "Paramètres d'index incompatibles."
            result = client.get(f"/catalog/documents/{did}/passages", headers=headers)
            result.raise_for_status()
            chunks = result.json()["passages"]
            expected = expected_chunks[did]
            assert {c["passage_id"] for c in chunks} == {c["passage_id"] for c in expected}
            assert all(c["content_sha256"] == row["sha256"] for c in chunks)
            indexed[did] = chunks
            rich.append({**row, "document_id": did})
            download = client.get(f"/catalog/documents/{did}/file", headers=headers)
            download.raise_for_status()
            assert sha256(download.content).hexdigest() == row["sha256"]
            report["documents"].append(
                {
                    "name": row["metadata"]["name"],
                    "family": family,
                    "document_id": did,
                    "passages_indexed": len(chunks),
                    "reused": reused,
                    "source_sha256": row["sha256"],
                }
            )
            (output / "indexation.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
            )
            print(
                f"{len(report['documents'])}/40 {path.name}: {len(chunks)} points réels"
                + (" (réutilisés)" if reused else ""),
                flush=True,
            )
        for account in ["responsable_pompes", "technicien_pompes", "responsable_compresseurs"]:
            headers = {"Authorization": "Bearer " + credentials[account]}
            family = "compresseurs" if account.endswith("compresseurs") else "pompes"
            for endpoint in ["/documents", "/catalog/documents"]:
                result = client.get(endpoint, headers=headers)
                result.raise_for_status()
                docs = result.json()
                ids = {d["document_id"] for d in docs}
                expected = {
                    r["document_id"] for r in rich if r["metadata"]["equipment_family"] == family
                }
                assert expected.issubset(ids)
                assert all((d.get("metadata", d)["allowed_groups"]) == [family] for d in docs)
                report["acl"].append(
                    {
                        "account": account,
                        "endpoint": endpoint,
                        "corpus_visible": len(expected),
                        "passed": True,
                    }
                )
            foreign = next(r for r in rich if r["metadata"]["equipment_family"] != family)
            for suffix in ["file", "details", "passages"]:
                result = client.get(
                    f"/catalog/documents/{foreign['document_id']}/{suffix}", headers=headers
                )
                assert result.status_code == 404
            visual_doc = next(
                r for r in prep["documents"] if r["family"] != family and r["visuals"]
            )
            figure_path = root / "data/processed/phase2" / visual_doc["run_id"] / "manifest.json"
            asset = json.loads(figure_path.read_text("utf-8"))["assets"][0]
            result = client.get(
                f"/multimodal/figures/{visual_doc['run_id']}/{asset['asset']['asset_id']}",
                headers=headers,
            )
            assert result.status_code == 404
        report["passages_indexed"] = sum(len(v) for v in indexed.values())
        report["collection"] = client.get("/health").json()["collection"]
        report["unique_documents"] = len(indexed)
        report["completed"] = True
    (output / "indexation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
    )
    annotation_root = root / "data/private/annotations/corpus-v1"
    annotation_root.mkdir(parents=True, exist_ok=True)
    exported = [
        passage_for_review(c, r["equipment_id"]).model_dump(mode="json")
        for r in rich
        for c in indexed[r["document_id"]]
    ]
    (annotation_root / "passages.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in exported), "utf-8"
    )
    pending = proposals(rich, indexed)
    (annotation_root / "triplets-a-revoir.jsonl").write_text(
        "".join(r.model_dump_json() + "\n" for r in pending), "utf-8"
    )
    print(
        f"{report['unique_documents']} documents, {report['passages_indexed']} points ; "
        f"{len(pending)} propositions NON vérifiées, aucun entraînement."
    )


if __name__ == "__main__":
    main()

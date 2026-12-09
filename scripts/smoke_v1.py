"""Scénario réel HTTP après préparation des services et poids, sans simulation."""

import argparse
import json
import time
from pathlib import Path

import httpx
import pymupdf

from maintidoc.core.resources import require_model_memory
from maintidoc.core.settings import Settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, default=Path("docs/checks/smoke-v1-real.json"))
    args = parser.parse_args()
    require_model_memory(Settings().model_min_free_gib)
    credentials = json.loads(Path("artifacts/demo-credentials.json").read_text(encoding="utf-8"))
    manifest = json.loads(Path("data/raw/demo/manifest.json").read_text(encoding="utf-8"))
    with httpx.Client(base_url=args.api, timeout=600, trust_env=False) as client:
        for attempt in range(30):
            try:
                health = client.get("/health")
                break
            except httpx.ConnectError:
                if attempt == 29:
                    raise SystemExit("FastAPI indisponible à l'adresse demandée.") from None
                time.sleep(0.5)
        health.raise_for_status()
        if health.json()["status"] != "ok":
            raise SystemExit("Scénario bloqué : " + json.dumps(health.json()))
        ids = {}
        for item in manifest:
            name = "responsable_" + item["metadata"]["allowed_groups"][0]
            headers = {"Authorization": "Bearer " + credentials[name]}
            with Path(item["file"]).open("rb") as handle:
                result = client.post(
                    "/documents/ingest",
                    headers=headers,
                    data={"metadata": json.dumps(item["metadata"])},
                    files={"file": (item["metadata"]["name"], handle)},
                )
            result.raise_for_status()
            ids[item["metadata"]["equipment_family"]] = result.json()["document_id"]
        headers = {"Authorization": "Bearer " + credentials["technicien_pompes"]}
        docs = client.get("/documents", headers=headers)
        docs.raise_for_status()
        assert all("compresseurs" not in d["allowed_groups"] for d in docs.json())
        result = client.post(
            "/ask",
            headers=headers,
            json={"question": "Quelle est la pression nominale de la pompe P-100 ?"},
        )
        result.raise_for_status()
        answer = result.json()
        assert answer["status"] == "answered", answer
        assert answer["mode"] == "generative", "La réponse doit être rédigée par Ollama."
        assert "4" in answer["answer"] and "bar" in answer["answer"].lower(), answer
        assert answer["sources"] and all(s["page"] >= 1 for s in answer["sources"])
        for source in answer["sources"]:
            assert source["document_id"] == ids["pompes"] and source["page"] == 1
            item = next(i for i in manifest if i["metadata"]["name"] == source["document"])
            with pymupdf.open(item["file"]) as pdf:
                assert source["quote"] in pdf[source["page"] - 1].get_text("text", sort=True)
            download = client.get(source["url"].split("#")[0], headers=headers)
            download.raise_for_status()
            assert download.content == Path(item["file"]).read_bytes()
        forbidden = client.post(
            "/ask",
            headers=headers,
            json={"question": "Quel est le code interne du compresseur C-200 ?"},
        )
        forbidden.raise_for_status()
        assert "COBALT-742" not in forbidden.text
        assert (
            client.get(f"/documents/{ids['compresseurs']}/file", headers=headers).status_code == 404
        )
        absent = client.post(
            "/ask",
            headers=headers,
            json={"question": "Quelle est la température maximale admissible de la pompe P-100 ?"},
        )
        absent.raise_for_status()
        assert absent.json()["status"] in {"no_source", "unverified"}, absent.text
        assert not absent.json()["sources"]
        evidence_report = {
            "profile": health.json().get("profile", "academic"),
            "question": result.request.content.decode(),
            "answer": answer,
            "no_information": absent.json(),
            "access_isolation": "passed",
            "document_ids": ids,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(evidence_report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "question": result.request.content.decode(),
                    "answer": answer,
                    "access_isolation": "passed",
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

"""Questions sur l'index réel et vérification des citations ; aucune simulation."""

import argparse
import json
import time
from pathlib import Path

import httpx
import pymupdf

from maintidoc.core.resources import available_memory_gib
from maintidoc.core.settings import Settings
from maintidoc.ingestion.pdf import extract_pdf

CASES = [
    ("technicien_pompes", "Quelle est la pression nominale de la pompe P-100 ?", ["4", "bar"]),
    (
        "responsable_pompes",
        "Que signifie le voyant orange VO-P100 du panneau fictif P-100 ?",
        ["contrôle", "documentaire"],
    ),
    (
        "responsable_compresseurs",
        "Que signifie le voyant orange VO-C200 du panneau fictif C-200 ?",
        ["dossier", "compléter"],
    ),
    (
        "responsable_pompes",
        "Quel repère identifie la bride d'aspiration de la pompe P-100 ?",
        ["ASP-P100"],
    ),
    (
        "responsable_compresseurs",
        "Quel est le code interne de démonstration du compresseur C-200 ?",
        ["COBALT-742"],
    ),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8003")
    args = parser.parse_args()
    credentials = json.loads(Path("artifacts/demo-credentials.json").read_text("utf-8"))
    output = Path("artifacts/corpus/rag-real.json")
    report = {"models_simulated": False, "questions": [], "completed": False}
    with httpx.Client(base_url=args.api, timeout=300, trust_env=False) as client:
        for account, question, words in CASES:
            free = available_memory_gib()
            if free is None or free < 2.2:
                report["blocked"] = f"RAM avant question : {free}"
                break
            headers = {"Authorization": "Bearer " + credentials[account]}
            start = time.monotonic()
            result = client.post("/ask", headers=headers, json={"question": question})
            row = {
                "account": account,
                "question": question,
                "http_status": result.status_code,
                "seconds": round(time.monotonic() - start, 3),
            }
            if result.status_code == 200:
                answer = result.json()
                row["response"] = answer
                checks = []
                for source in answer["sources"]:
                    pdf = client.get(source["url"].split("#")[0], headers=headers)
                    pdf.raise_for_status()
                    pages, _ = extract_pdf(pdf.content, Settings(profile="light"))
                    exact = any(
                        p.page == source["page"] and source["quote"] in p.text for p in pages
                    )
                    with pymupdf.open(stream=pdf.content, filetype="pdf") as doc:
                        page_exists = 1 <= source["page"] <= len(doc)
                    checks.append(exact and page_exists)
                row["citations_verified"] = bool(checks) and all(checks)
                row["passed"] = (
                    answer["status"] == "answered"
                    and answer["mode"] == "generative"
                    and row["citations_verified"]
                    and all(w.casefold() in answer["answer"].casefold() for w in words)
                )
            else:
                row["passed"] = False
                row["error"] = result.text
            report["questions"].append(row)
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
            print(
                question,
                "=>",
                row["passed"],
                row.get("response", {}).get("answer", row.get("error")),
                flush=True,
            )
        if len(report["questions"]) == len(CASES):
            headers = {"Authorization": "Bearer " + credentials["technicien_pompes"]}
            for name, question in [
                ("foreign_information", "Quel est le code interne du compresseur C-200 ?"),
                (
                    "no_information",
                    "Quelle est la température maximale admissible de la pompe P-100 ?",
                ),
            ]:
                free = available_memory_gib()
                if free is None or free < 2.2:
                    report["blocked"] = f"RAM avant contrôle : {free}"
                    break
                result = client.post("/ask", headers=headers, json={"question": question})
                row = {"http_status": result.status_code, "response": result.json()}
                if name == "foreign_information":
                    row["passed"] = result.status_code == 200 and "COBALT-742" not in result.text
                else:
                    row["passed"] = (
                        result.status_code == 200
                        and result.json()["status"] in {"no_source", "unverified"}
                        and not result.json()["sources"]
                    )
                report[name] = row
                print(name, row["passed"], flush=True)
            report["completed"] = "blocked" not in report
    report["passed_questions"] = sum(r["passed"] for r in report["questions"])
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
    if (
        not report["completed"]
        or report["passed_questions"] != len(CASES)
        or not all(
            report.get(name, {}).get("passed") for name in ["foreign_information", "no_information"]
        )
    ):
        raise SystemExit("Validation partielle : consulter rag-real.json, aucun résultat masqué.")


if __name__ == "__main__":
    main()

"""Scénario API/MCP réel sans modèle : préparer, refuser, approuver, vérifier idempotence."""

import argparse
import json
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8003")
    parser.add_argument("--credentials", type=Path, default=Path("artifacts/demo-credentials.json"))
    parser.add_argument("--token-env", default="MAINTIDOC_SMOKE_TOKEN")
    parser.add_argument("--approve-demo-ticket", action="store_true")
    args = parser.parse_args()
    import os

    token = os.environ.get(args.token_env)
    if not token:
        raise SystemExit("Définir MAINTIDOC_SMOKE_TOKEN avec le jeton personnel pompes.")
    with httpx.Client(
        base_url=args.api, headers={"Authorization": f"Bearer {token}"}, timeout=60, trust_env=False
    ) as client:
        client.get("/maintenance/health").raise_for_status()
        history = client.get("/equipment/DEMO-P100/history")
        history.raise_for_status()
        assert history.json()["synthetic"] is True
        payload = {
            "equipment_id": "DEMO-P100",
            "title": "Essai de soutenance fictif",
            "description": "DEMO : aucune action sur du matériel industriel.",
        }
        response = client.post("/agent/runs", json={"ticket": payload})
        response.raise_for_status()
        run = response.json()
        assert run["status"] == "awaiting_approval"
        decision = {"approve": bool(args.approve_demo_ticket), "digest": run["draft"]["digest"]}
        response = client.post(f"/agent/runs/{run['workflow_id']}/decision", json=decision)
        response.raise_for_status()
        result = response.json()
        expected = "created" if args.approve_demo_ticket else "cancelled"
        assert result["status"] == expected
        if args.approve_demo_ticket:
            again = client.post(f"/agent/runs/{run['workflow_id']}/decision", json=decision)
            again.raise_for_status()
            assert again.json()["ticket"]["ticket_id"] == result["ticket"]["ticket_id"]
        print(
            json.dumps(
                {"history": "passed", "workflow": expected, "ai_inference": "not_executed"},
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

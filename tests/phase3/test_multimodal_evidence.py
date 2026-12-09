"""Régression du contrôle de preuve : modèles simulés, stockage et graphe réels."""

import pytest

from maintidoc.agents.workflow import AgentRequest, AgentWorkflow
from maintidoc.security.auth import Principal
from maintidoc.storage.maintenance import MaintenanceStore


@pytest.mark.parametrize("multimodal", [True, False])
@pytest.mark.parametrize("has_evidence", [True, False])
def test_graph_accepts_validated_citations_and_refuses_missing_evidence(
    tmp_path, multimodal, has_evidence
):
    store = MaintenanceStore("sqlite:///" + str(tmp_path / "evidence.db"))
    result = {
        "status": "answered",
        "answer": "Réponse de fixture ; aucune inférence réelle.",
        "citations" if multimodal else "sources": [
            {"document_id": "a" * 64, "document": "FIXTURE.pdf", "page": 1}
        ]
        if has_evidence
        else [],
    }
    response = (
        {"execution_mode": "simulated", "analysis": result}
        if multimodal
        else {**result, "mode": "extractive"}
    )
    agent = AgentWorkflow(
        store,
        lambda token: None,
        lambda question, user: response,
        image_answer=lambda request, user: response,
    )
    try:
        run = agent.start(
            AgentRequest(
                question="Question de fixture",
                photo_id="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" if multimodal else None,
            ),
            Principal(name="fixture", groups=["pompes"]),
            "unused",
        )
        actual = run["answer"].get("analysis", run["answer"])
        assert actual["status"] == ("answered" if has_evidence else "unverified")
        if has_evidence and multimodal:
            assert run["answer"]["execution_mode"] == "simulated"
        assert "verify_sources" in run["trace"]
    finally:
        store.engine.dispose()

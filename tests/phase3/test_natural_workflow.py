"""Graphe et SQLite réels ; réponse documentaire et transport remplacés explicitement."""

import pytest

from maintidoc.agents.workflow import AgentRequest, AgentWorkflow, ApprovalRequest
from maintidoc.core.errors import NotFound, Unavailable
from maintidoc.core.execution import ExecutionBudget, execution_scope, reserve_call
from maintidoc.security.auth import Principal
from maintidoc.storage.maintenance import MaintenanceStore


@pytest.fixture
def flow(tmp_path):
    store = MaintenanceStore("sqlite:///" + str(tmp_path / "natural.db"))
    store.seed()
    user = Principal(name="fixture", groups=["pompes"])
    calls = []

    class Tools:
        def call(self, name, args):
            reserve_call("mcp")
            calls.append(name)
            if name == "get_equipment_history":
                return store.history(args["equipment_id"], user)
            if name == "get_open_tickets":
                return store.open_tickets(args["equipment_id"], user)
            return store.create_ticket(**args, user=user)

    def answer(question, user):
        reserve_call("model")
        return {
            "status": "answered",
            "mode": "extractive",
            "answer": "Réponse SYNTHÉTIQUE de test.",
            "sources": [
                {
                    "document": "FIXTURE.pdf",
                    "document_id": "a" * 64,
                    "page": 1,
                    "quote": "Extrait de fixture, aucune inférence réelle.",
                }
            ],
        }

    agent = AgentWorkflow(store, lambda token: Tools(), answer)
    yield agent, store, user, calls
    store.engine.dispose()


def test_history_and_tickets_are_selected_without_model_or_checkbox(flow):
    agent, _, user, calls = flow
    run = agent.start(
        AgentRequest(question="Consulte l’historique et les tickets ouverts de DEMO-P100."),
        user,
        "fixture",
    )
    assert run["request"]["equipment_id"] == "DEMO-P100"
    assert run["history"]["equipment_id"] == "DEMO-P100"
    assert run["open_tickets"] == []
    assert calls == ["get_equipment_history", "get_open_tickets"]
    assert run["execution"]["model_calls"] == 0
    assert run["execution"]["mcp_calls"] == 2


def test_supported_ticket_is_prepared_then_paused_and_not_retrieved_again(flow):
    agent, store, user, calls = flow
    run = agent.start(
        AgentRequest(
            question="Quelle est la pression de P100 ? Consulte l’historique "
            "et les tickets ouverts et prépare un ticket de contrôle."
        ),
        user,
        "fixture",
    )
    assert run["status"] == "awaiting_approval"
    assert "FIXTURE.pdf" in run["draft"]["description"]
    assert "page 1" in run["draft"]["description"]
    assert store.open_tickets("DEMO-P100", user) == []
    approved = agent.resume(
        run["workflow_id"],
        ApprovalRequest(approve=True, digest=run["draft"]["digest"]),
        user,
        "fixture",
    )
    assert approved["status"] == "created"
    assert calls == ["get_equipment_history", "get_open_tickets", "create_ticket"]
    assert approved["execution"]["mcp_calls"] == 3
    assert approved["execution"]["model_calls"] == 1
    assert len(store.open_tickets("DEMO-P100", user)) == 1
    assert (
        agent.resume(
            run["workflow_id"],
            ApprovalRequest(approve=True, digest=run["draft"]["digest"]),
            user,
            "fixture",
        )["ticket"]
        == approved["ticket"]
    )
    assert len(calls) == 3


def test_conditional_ticket_requires_clarification(flow):
    agent, _, user, _ = flow
    run = agent.start(
        AgentRequest(question="Quelle est la pression de P100 ? Prépare un ticket si nécessaire."),
        user,
        "fixture",
    )
    assert not run.get("draft")
    assert "Confirmez" in run["ticket_clarification"]


def test_natural_equipment_cannot_cross_acl(flow):
    agent, _, user, calls = flow
    with pytest.raises(NotFound):
        agent.start(AgentRequest(question="Consulte l’historique DEMO-C200."), user, "fixture")
    assert calls == []


def test_equipment_conflict_requests_clarification(flow):
    agent, _, user, calls = flow
    run = agent.start(
        AgentRequest(question="Historique DEMO-P100 et DEMO-C200", equipment_id="DEMO-P100"),
        user,
        "fixture",
    )
    assert run["answer"]["status"] == "clarification"
    assert calls == []


@pytest.mark.parametrize("kind, maximum", [("mcp", 3), ("model", 6)])
def test_execution_call_limits(kind, maximum):
    with execution_scope():
        for _ in range(maximum):
            reserve_call(kind)
        with pytest.raises(Unavailable):
            reserve_call(kind)


def test_deadline_and_human_wait_are_separate(monkeypatch):
    budget = ExecutionBudget(previous_seconds=10, started=100)
    monkeypatch.setattr("maintidoc.core.execution.monotonic", lambda: 120)
    assert budget.remaining() == 30
    monkeypatch.setattr("maintidoc.core.execution.monotonic", lambda: 151)
    with pytest.raises(Unavailable):
        budget.remaining()


def test_tool_instructions_do_not_pollute_documentary_query():
    from maintidoc.agents.planning import plan_request

    _, plan = plan_request(
        {
            "question": "Quelle est la pression de P100 ? "
            "Consulte l’historique et prépare un ticket."
        },
        [{"equipment_id": "DEMO-P100"}],
    )
    assert plan["documentary_question"] == "Quelle est la pression de P100 ?"
    assert plan["history"] and plan["draft_ticket"]


def test_history_question_mark_does_not_trigger_a_model():
    from maintidoc.agents.planning import plan_request

    _, plan = plan_request(
        {"question": "Quel est l’historique de P100 ?"}, [{"equipment_id": "DEMO-P100"}]
    )
    assert plan["history"] and not plan["documentary"]

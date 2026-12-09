"""Graphe véritable, interruption humaine ; état métier durable sans exécution arbitraire."""

from hashlib import sha256
from pathlib import Path
from threading import RLock
from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from maintidoc.core.errors import Forbidden


class TicketContent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    equipment_id: str = Field(pattern=r"^DEMO-[A-Za-z0-9-]{1,60}$")
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=4000)


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(default="", max_length=2000)
    equipment_id: str | None = Field(default=None, pattern=r"^DEMO-[A-Za-z0-9-]{1,60}$")
    include_history: StrictBool = False
    photo_id: str | None = Field(default=None, pattern=r"^[a-f0-9-]{36}$")
    ticket: TicketContent | None = None


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approve: StrictBool
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class State(TypedDict, total=False):
    request: dict
    answer: dict
    history: dict
    draft: dict
    approval_token: str
    ticket: dict
    trace: list[str]
    intent: list[str]
    response: dict
    prompt: dict


class AgentWorkflow:
    def __init__(self, store, tools_factory, answer, image_answer=None):
        self.store, self.tools_factory = store, tools_factory
        self.answer, self.image_answer = answer, image_answer
        self.lock = RLock()

    def graph(self, user, tools):
        graph = StateGraph(State)

        def node(name, action):
            def run(state):
                return {**action(state), "trace": [*state.get("trace", []), name]}

            graph.add_node(name, run)

        def identity(s):
            req = s["request"]
            for eid in {req.get("equipment_id"), (req.get("ticket") or {}).get("equipment_id")}:
                if eid:
                    self.store.history(eid, user)
            return {}

        def retrieve(s):
            req = s["request"]
            if s.get("answer"):
                return {}  # Reprise durable : ne pas relancer les modèles.
            if req.get("photo_id"):
                if self.image_answer is None:
                    raise Forbidden("Analyse photographique non configurée.")
                return {"answer": self.image_answer(req, user)}
            if req.get("question", "").strip():
                return {"answer": self.answer(req["question"], user)}
            return {
                "answer": {
                    "status": "clarification",
                    "answer": "Précisez votre question ; le ticket reste un brouillon fictif.",
                    "sources": [],
                    "mode": "none",
                }
            }

        def history(s):
            req = s["request"]
            if req.get("include_history") and req.get("equipment_id"):
                return {
                    "history": tools.call(
                        "get_equipment_history",
                        {
                            "equipment_id": req["equipment_id"],
                        },
                    )
                }
            return {}

        def verify(s):
            answer = s["answer"].get("analysis", s["answer"])
            if answer.get("status") == "answered" and not (
                answer.get("sources") or answer.get("analysis", {}).get("citations")
            ):
                return {
                    "answer": {
                        "status": "unverified",
                        "answer": "Source non vérifiable : précisez votre demande.",
                        "sources": [],
                        "mode": "none",
                    }
                }
            return {}

        def analyze(s):
            req = s["request"]
            intents = []
            if req.get("photo_id"):
                intents.append("photo")
            elif req.get("question", "").strip():
                intents.append("documentary")
            if req.get("include_history"):
                intents.append("history")
            if req.get("ticket"):
                intents.append("draft_ticket")
            return {"intent": intents or ["clarification"]}

        def respond(s):
            return {
                "response": {
                    "documentary": s["answer"],
                    "history": s.get("history"),
                    "scope": "synthetic_equipment_only",
                }
            }

        def draft(s):
            if s.get("draft"):
                return {"draft": self.store.get_draft(s["draft"]["draft_id"], user)}
            if s["request"].get("ticket"):
                return {"draft": self.store.draft(s["request"]["ticket"], user)}
            return {}

        def approval(s):
            decision = interrupt(
                {
                    "draft": s["draft"],
                    "message": "Approbation explicite requise : équipement FICTIF uniquement.",
                }
            )
            # Le jeton n'est injecté que par resume(), après validation serveur.
            if not isinstance(decision, dict) or not decision.get("approval_token"):
                raise Forbidden("Aucune approbation serveur.")
            return {"approval_token": decision["approval_token"]}

        def execute(s):
            d = s["draft"]
            return {
                "ticket": tools.call(
                    "create_ticket",
                    {
                        **{k: d[k] for k in ["equipment_id", "title", "description"]},
                        "approval_token": s["approval_token"],
                    },
                )
            }

        for name, action in [
            ("identity", identity),
            ("analyze", analyze),
            ("retrieve", retrieve),
            ("history", history),
            ("verify_sources", verify),
            ("respond", respond),
            ("draft", draft),
            ("human_approval", approval),
            ("execute", execute),
        ]:
            node(name, action)
        chain = [
            START,
            "identity",
            "analyze",
            "retrieve",
            "history",
            "verify_sources",
            "respond",
            "draft",
        ]
        for source, target in zip(chain, chain[1:], strict=False):
            graph.add_edge(source, target)
        graph.add_conditional_edges("draft", lambda s: "human_approval" if s.get("draft") else END)
        graph.add_edge("human_approval", "execute")
        graph.add_edge("execute", END)
        return graph.compile(checkpointer=InMemorySaver())

    def start(self, request, user, token):
        with self.lock:
            fid = uuid4().hex
            graph = self.graph(user, self.tools_factory(token))
            result = graph.invoke(
                {
                    "request": request.model_dump(),
                    "prompt": {
                        "version": "1.0.0",
                        "sha256": sha256(
                            Path("configs/prompts/agent-v1.json").read_bytes()
                        ).hexdigest(),
                    },
                },
                {
                    "configurable": {
                        "thread_id": fid,
                    }
                },
            )
            return self.save(fid, user, result)

    def save(self, fid, user, result):
        # Aucun jeton d'approbation ne sort du serveur ni n'est journalisé.
        clean = {k: v for k, v in result.items() if k not in {"approval_token", "__interrupt__"}}
        if clean.get("draft"):
            clean["draft"] = self.store.get_draft(clean["draft"]["draft_id"], user)
        clean["authorized_groups"] = sorted(user.groups)
        clean["status"] = (
            "created"
            if clean.get("ticket")
            else ("awaiting_approval" if clean.get("draft") else "completed")
        )
        self.store.save_flow(fid, user, clean)
        return {"workflow_id": fid, **clean}

    def resume(self, fid, decision, user, token):
        with self.lock:
            saved = self.store.load_flow(fid, user)
            if saved["status"] == "created":
                return {"workflow_id": fid, **saved}
            if saved["status"] != "awaiting_approval":
                raise Forbidden("Ce workflow n'attend aucune approbation.")
            did = saved["draft"]["draft_id"]
            current = self.store.get_draft(did, user)
            if decision.digest != current["digest"]:
                raise Forbidden("Le contenu affiché ne correspond plus au brouillon.")
            if current["status"] == "created":
                saved["ticket"] = self.store.ticket_for_draft(did, user)
                return self.save(fid, user, saved)
            if not decision.approve:
                self.store.cancel(did, user)
                saved["draft"] = self.store.get_draft(did, user)
                saved["status"] = "cancelled"
                self.store.save_flow(fid, user, saved)
                return {"workflow_id": fid, **saved}
            # Reconstruction depuis état métier durable, arrêt avant effet d'écriture.
            graph = self.graph(user, self.tools_factory(token))
            config = {"configurable": {"thread_id": fid}}
            graph.invoke({k: v for k, v in saved.items() if k != "status"}, config)
            approval_token = self.store.approve(did, decision.digest, user)
            result = graph.invoke(Command(resume={"approval_token": approval_token}), config)
            return self.save(fid, user, result)

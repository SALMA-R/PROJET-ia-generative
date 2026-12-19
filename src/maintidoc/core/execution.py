"""Budgets par workflow ; aucun contenu utilisateur dans les métriques."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from time import monotonic

from maintidoc.core.errors import Unavailable

CURRENT = ContextVar("maintidoc_execution", default=None)


@dataclass
class ExecutionBudget:
    mcp_calls: int = 0
    model_calls: int = 0
    previous_seconds: float = 0
    started: float = field(default_factory=monotonic)

    def remaining(self):
        remaining = 60 - self.previous_seconds - (monotonic() - self.started)
        if remaining <= 0:
            raise Unavailable("Budget de 60 secondes atteint. Aucun nouvel outil n’est exécuté.")
        return remaining

    def reserve(self, kind):
        self.remaining()
        attribute, maximum = ("mcp_calls", 3) if kind == "mcp" else ("model_calls", 6)
        value = getattr(self, attribute)
        if value >= maximum:
            raise Unavailable(f"Limite de {maximum} appels {kind} atteinte pour cette demande.")
        setattr(self, attribute, value + 1)

    def snapshot(self):
        return {
            "mcp_calls": self.mcp_calls,
            "model_calls": self.model_calls,
            "automatic_seconds": round(self.previous_seconds + monotonic() - self.started, 3),
            "limits": {"mcp_calls": 3, "model_calls": 6, "automatic_seconds": 60},
        }


@contextmanager
def execution_scope(previous=None):
    previous = previous or {}
    budget = ExecutionBudget(
        mcp_calls=previous.get("mcp_calls", 0),
        model_calls=previous.get("model_calls", 0),
        previous_seconds=previous.get("automatic_seconds", 0),
    )
    handle = CURRENT.set(budget)
    try:
        yield budget
    finally:
        CURRENT.reset(handle)


def reserve_call(kind):
    budget = CURRENT.get()
    if budget:
        budget.reserve(kind)


def bounded_timeout(configured):
    budget = CURRENT.get()
    return min(configured, budget.remaining()) if budget else configured

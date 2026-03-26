"""Agent registry — maps agent names to adapter classes."""

from __future__ import annotations

from .base import BaseAgent, AgentResult
from .gemini import GeminiAgent

# Register all known agents here. To add a new agent:
# 1. Create a new module in evaluator/agents/ (e.g. copilot.py)
# 2. Subclass BaseAgent, implement build_command() and parse_metrics()
# 3. Add it to _REGISTRY below

_REGISTRY: dict[str, type[BaseAgent]] = {
    "gemini": GeminiAgent,
}


def get_agent(name: str) -> BaseAgent:
    """Look up an agent adapter by name."""
    cls = _REGISTRY.get(name)
    if cls is None:
        available = ", ".join(sorted(_REGISTRY))
        raise ValueError(f"Unknown agent '{name}'. Available: {available}")
    return cls()


def list_agents() -> list[str]:
    return sorted(_REGISTRY)


__all__ = ["BaseAgent", "AgentResult", "get_agent", "list_agents"]

"""Explicit capability registry for NOVA's current public demo.

This is a deterministic declaration of implemented capabilities, not an AI
classifier. Unknown requests are treated as unsupported until reviewed.
"""

from __future__ import annotations

import re
from typing import Any

_CAPABILITIES: dict[str, dict[str, Any]] = {
    "arithmetic": {
        "supported": True,
        "description": "Basic addition, subtraction, multiplication, and division.",
    },
    "external_ai_reasoning": {
        "supported": False,
        "description": "No external AI model is connected.",
    },
    "arbitrary_code_execution": {
        "supported": False,
        "description": "The public service does not execute visitor-supplied code.",
    },
    "persistent_storage": {
        "supported": False,
        "description": "Experiment evidence currently exists only in process memory.",
    },
    "web_research": {
        "supported": True,
        "description": "Searches Wikipedia and Crossref public APIs and returns source-attributed evidence for human review.",
    },
    "machine_learning_training": {
        "supported": False,
        "description": "The current model is an evidence mapping, not a trained ML model.",
    },
}

_ALIASES = {
    "addition": "arithmetic",
    "subtraction": "arithmetic",
    "multiplication": "arithmetic",
    "division": "arithmetic",
    "ai": "external_ai_reasoning",
    "code_execution": "arbitrary_code_execution",
    "database": "persistent_storage",
    "internet_research": "web_research",
    "research": "web_research",
    "online_research": "web_research",
    "ml_training": "machine_learning_training",
}


def list_capabilities() -> list[dict[str, Any]]:
    """Return a stable, inspectable list of declared capabilities."""
    return [
        {"capability": name, **details}
        for name, details in _CAPABILITIES.items()
    ]


def assess_capability(requested: str) -> dict[str, Any]:
    """Assess a named capability before work is attempted.

    Unknown capabilities fail closed: NOVA does not claim support unless the
    capability is explicitly registered as implemented.
    """
    normalized = re.sub(r"[\s-]+", "_", requested.strip().lower()).strip("_")
    canonical = _ALIASES.get(normalized, normalized)
    details = _CAPABILITIES.get(canonical)

    if details is None:
        return {
            "requested": requested,
            "capability": canonical,
            "supported": False,
            "decision": "not_supported",
            "reason": "This capability is not registered in NOVA's verified capability list.",
            "should_attempt": False,
        }

    supported = bool(details["supported"])
    return {
        "requested": requested,
        "capability": canonical,
        "supported": supported,
        "decision": "supported" if supported else "not_supported",
        "reason": details["description"],
        "should_attempt": supported,
    }

"""Guardrail: модель пропонує, програма вирішує."""

from .errors import DecisionError

# Простір дій: обов'язкові й необов'язкові аргументи кожної дії
ALLOWED_ACTIONS: dict[str, dict[str, set[str]]] = {
    "search_knowledge": {"required": {"query"}, "optional": {"tag"}},
    "read_note": {"required": {"path"}, "optional": set()},
    "finish": {"required": {"answer"}, "optional": set()},
}

MAX_ARGUMENT_LENGTH = {"query": 300, "tag": 60, "path": 300, "answer": 8000}


def validate_decision(decision: dict) -> None:
    """Перевіряє рішення до виконання; за порушення піднімає DecisionError."""
    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")

    action = decision.get("action")
    if action not in ALLOWED_ACTIONS:
        raise DecisionError(f"unknown action: {action!r}")

    arguments = decision.get("arguments")
    if not isinstance(arguments, dict):
        raise DecisionError("arguments must be a JSON object")

    spec = ALLOWED_ACTIONS[action]
    missing = spec["required"] - arguments.keys()
    if missing:
        raise DecisionError(f"missing arguments for {action}: {sorted(missing)}")
    extra = arguments.keys() - spec["required"] - spec["optional"]
    if extra:
        raise DecisionError(f"unexpected arguments for {action}: {sorted(extra)}")

    for key, value in arguments.items():
        if value in (None, "") and key in spec["optional"]:
            continue
        if not isinstance(value, str) or not value.strip():
            raise DecisionError(f"argument {key!r} must be a non-empty string")
        if len(value) > MAX_ARGUMENT_LENGTH[key]:
            raise DecisionError(f"argument {key!r} is too long ({len(value)} characters)")

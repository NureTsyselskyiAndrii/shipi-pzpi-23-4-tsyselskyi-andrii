"""Модульні тести ADK-агента без звернень до API."""

from app.agent import INSTRUCTION, root_agent
from app.environment import NOT_FOUND, lookup_owasp_risk, suggest_control


def test_tools_are_registered() -> None:
    names = {
        getattr(tool, "__name__", getattr(tool, "name", ""))
        for tool in root_agent.tools
    }
    assert names == {"lookup_owasp_risk", "suggest_control"}


def test_instruction_has_required_sections() -> None:
    for section in (
        "ROLE:",
        "PURPOSE:",
        "LANGUAGE:",
        "BEHAVIOR RULES:",
        "LIMITATIONS:",
    ):
        assert section in INSTRUCTION
    rules = [
        line for line in INSTRUCTION.splitlines() if line[:2].rstrip(".").isdigit()
    ]
    assert len(rules) >= 5
    assert "helpful AI assistant" not in INSTRUCTION


def test_tool_docstrings_explain_usage() -> None:
    for tool in (lookup_owasp_risk, suggest_control):
        doc = tool.__doc__ or ""
        assert "Use it when" in doc and "Args:" in doc and "Returns:" in doc


def test_lookup_tool_results() -> None:
    assert lookup_owasp_risk("A01:2025").startswith(
        "a01: A01:2025 Broken Access Control"
    )
    assert lookup_owasp_risk("rad").startswith(NOT_FOUND)
    assert suggest_control("a07").startswith("a07 controls (A07:2025): 1) ")

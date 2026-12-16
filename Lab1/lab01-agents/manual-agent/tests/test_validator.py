import pytest

from agent.errors import DecisionError
from agent.reasoning import build_observation, parse_decision
from agent.validator import validate_decision


@pytest.mark.parametrize("decision", [
    {"action": "lookup_owasp_risk", "arguments": {"risk": "a01"}},
    {"action": "suggest_control", "arguments": {"risk": "a05"}},
    {"action": "finish", "arguments": {"answer": "Відповідь."}, "decision_summary": "Done."},
])
def test_valid_decisions(decision):
    validate_decision(decision)


@pytest.mark.parametrize("decision", [
    {"action": "delete_files", "arguments": {}},                     # дії немає у whitelist
    {"action": "search_google", "arguments": {"query": "owasp"}},    # вигадана дія
    {"action": "lookup_owasp_risk", "arguments": {}},                # бракує аргументу
    {"action": "lookup_owasp_risk", "arguments": {"risk": 5}},       # хибний тип
    {"action": "lookup_owasp_risk", "arguments": {"risk": "   "}},   # порожнє значення
    {"action": "lookup_owasp_risk", "arguments": {"risk": "a01", "x": "1"}},  # зайвий аргумент
    {"action": "finish"},                                            # немає arguments
    ["finish"],                                                      # не об'єкт
])
def test_invalid_decisions(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)


@pytest.mark.parametrize("text", ["Мабуть, варто пошукати A01", '{"action": "finish"', None, "[1, 2]"])
def test_parse_decision_rejects_non_objects(text):
    with pytest.raises(DecisionError):
        parse_decision(text)


def test_observation_contains_goal_and_verified_facts():
    text = build_observation("Що таке A01?", ["a01: A01:2025 Broken Access Control ..."], 2, 6)
    assert "GOAL:\nЩо таке A01?" in text
    assert "CURRENT STEP: 2 of 6" in text
    assert "- a01: A01:2025" in text
    assert "lookup_owasp_risk, suggest_control, finish" in text

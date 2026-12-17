import pytest

from agent.errors import DecisionError
from agent.reasoning import build_observation, parse_decision
from agent.validator import validate_decision


@pytest.mark.parametrize("decision", [
    {"action": "search_knowledge", "arguments": {"query": "модулі Terraform"}},
    {"action": "search_knowledge", "arguments": {"query": "VPC", "tag": "мережа"}},
    {"action": "search_knowledge", "arguments": {"query": "VPC", "tag": None}},
    {"action": "read_note", "arguments": {"path": "Terraform/Модулі.md"}},
    {"action": "finish", "arguments": {"answer": "Відповідь [[Модулі#Структура]]."}},
])
def test_valid_decisions(decision):
    validate_decision(decision)


@pytest.mark.parametrize("decision", [
    {"action": "delete_note", "arguments": {"path": "Terraform/Модулі.md"}},   # немає в просторі дій
    {"action": "write_note", "arguments": {"path": "x", "text": "y"}},          # запис заборонено
    {"action": "search_knowledge", "arguments": {}},                            # бракує query
    {"action": "search_knowledge", "arguments": {"query": "VPC", "k": "10"}},  # зайвий аргумент
    {"action": "search_knowledge", "arguments": {"query": "   "}},              # порожній запит
    {"action": "search_knowledge", "arguments": {"query": "x" * 301}},          # задовгий запит
    {"action": "read_note", "arguments": {"path": 42}},                         # хибний тип
    {"action": "finish"},                                                       # немає arguments
    "finish",                                                                   # не об'єкт
])
def test_invalid_decisions(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)


@pytest.mark.parametrize("text", ["Мабуть, варто пошукати", '{"action": "finish"', None, "[1]"])
def test_parse_decision_rejects_non_objects(text):
    with pytest.raises(DecisionError):
        parse_decision(text)


def test_observation_lists_knowledge_actions():
    text = build_observation("Що таке VPC?", ['<fragment source="[[VPC#Що це]]">'], 2, 8)
    assert "GOAL:\nЩо таке VPC?" in text
    assert "CURRENT STEP: 2 of 8" in text
    assert "search_knowledge, read_note, finish" in text

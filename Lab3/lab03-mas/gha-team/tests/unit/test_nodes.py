"""Модульні тести детермінованих функцій (без графа і без моделі)."""

import pytest

from app.nodes import (
    clean_yaml,
    render_report,
    unpinned_reason,
    workflow_facts,
    workflow_issues,
)
from tests.fixtures import APPROVE, COST_REVIEW, GOOD, GOOD_YAML, SEC


def test_good_workflow_passes():
    assert workflow_issues(GOOD_YAML) == []


def test_on_key_as_boolean_or_quoted_string_is_accepted():
    # PyYAML (YAML 1.1) читає `on:` як True, а `'on':` - як рядок; обидва коректні
    quoted = GOOD_YAML.replace("\non:\n", "\n'on':\n")
    assert quoted != GOOD_YAML
    assert workflow_issues(GOOD_YAML) == [] and workflow_issues(quoted) == []


@pytest.mark.parametrize(
    "text, expected",
    [
        ("name: CI\non: [push\n", "YAML не розбирається"),
        ("- just\n- a list\n", "Корінь YAML"),
        (
            "name: CI\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo\n",
            "Немає ключа on",
        ),
        ("name: CI\non: push\n", "Немає непорожнього ключа jobs"),
        ("on: push\njobs:\n  a:\n    steps:\n      - run: echo\n", "немає runs-on"),
        ("on: push\njobs:\n  a:\n    runs-on: ubuntu-24.04\n", "немає steps"),
    ],
)
def test_structural_problems(text, expected):
    assert any(expected in issue for issue in workflow_issues(text))


@pytest.mark.parametrize(
    "uses",
    [
        "actions/checkout",
        "actions/checkout@main",
        "actions/checkout@master",
        "org/action@latest",
        "org/action@release/v1",
        "docker://alpine",
        "docker://alpine:latest",
    ],
)
def test_unpinned_actions_are_reported(uses):
    assert unpinned_reason(uses) is not None


@pytest.mark.parametrize(
    "uses",
    [
        "actions/checkout@v4",
        "actions/setup-python@v5.1.0",
        "org/action@1.2.3",
        "actions/checkout@" + "a" * 40,
        "./.github/actions/build",
        "docker://alpine:3.20",
        "docker://alpine@sha256:" + "b" * 64,
        "org/repo/.github/workflows/build.yml@v2",
    ],
)
def test_pinned_actions_pass(uses):
    assert unpinned_reason(uses) is None


def test_unpinned_step_is_located():
    issues = workflow_issues(GOOD_YAML.replace("@v4", "@main"))
    assert issues == [
        "job test, step 1: дію actions/checkout@main прив'язано до "
        "рухомого посилання 'main', а не до версії."
    ]


def test_fenced_yaml_is_cleaned():
    assert clean_yaml("```yaml\n" + GOOD_YAML + "```") == GOOD_YAML
    assert workflow_issues("```yaml\n" + GOOD_YAML + "```") == []


def test_workflow_facts():
    facts = workflow_facts(GOOD_YAML)
    assert facts == {
        "parses": True,
        "jobs": 1,
        "actions": 2,
        "pinned_actions": 2,
        "explicit_permissions": True,
        "all_jobs_timeout": True,
        "concurrency": True,
        "cache": True,
    }
    assert workflow_facts("on: [push\n")["parses"] is False
    assert workflow_facts("- a\n- b\n")["parses"] is False


def test_render_report_sections():
    report = render_report(
        {
            "request": "CI",
            "draft": GOOD,
            "security_review": SEC,
            "cost_review": COST_REVIEW,
            "verdict": APPROVE,
            "drafts": 1,
            "stop_reason": "approved",
        }
    )
    for section in (
        "## Workflow",
        "```yaml",
        "## Детермінована перевірка",
        "дій зафіксовано: 2 з 2",
        "## Безпека",
        "## Вартість (оцінка 4 хв",
        "APPROVE після 1 чернеток (причина зупинки: approved)",
    ):
        assert section in report

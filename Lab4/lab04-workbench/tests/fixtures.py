"""Готові відповіді агентів (ЛР 3) для тестів і демонстраційного режиму."""

# Маркери - унікальні фрагменти інструкцій агентів (app/agents.py)
WRITER = "writes GitHub Actions workflows"
SECURITY = "application security engineer"
COST = "FinOps-minded CI engineer"
LEAD = "You are the DevOps lead"

REQUEST = "CI для Python-бібліотеки: pytest на Python 3.12 для кожного push у main."

GOOD_YAML = """\
name: CI
on:
  push:
    branches: [main]
permissions:
  contents: read
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true
jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - run: pip install -e .[test] && pytest -q
"""

GOOD = {
    "file_name": "ci.yml",
    "workflow_yaml": GOOD_YAML,
    "design_notes": [
        "Тригер push у main, один job test",
        "Версії дій зафіксовано тегами [[Semantic Versioning#Правила]]",
    ],
    "assumptions": ["Залежності для тестів описано в extras test"],
}
UNPINNED_YAML = GOOD_YAML.replace("actions/checkout@v4", "actions/checkout@main")
SEC = {
    "least_privilege_permissions": True,
    "findings": [
        {
            "category": "supply_chain",
            "severity": "low",
            "issue": "дії зафіксовано тегами, а не SHA",
            "recommendation": "для сторонніх дій використовувати повний SHA коміту",
        }
    ],
}
COST_REVIEW = {
    "estimated_minutes_per_run": 4,
    "findings": [
        {
            "impact": "low",
            "issue": "workflow запускається і для змін лише в документації",
            "recommendation": "додати paths-ignore: ['docs/**']",
        }
    ],
}
APPROVE = {"decision": "APPROVE", "comments": []}
TEAM_SCRIPT = {WRITER: [GOOD], SECURITY: [SEC], COST: [COST_REVIEW], LEAD: [APPROVE]}

QUESTION = "Як нумерувати версії релізів?"
ANSWER = (
    "Версія має формат MAJOR.MINOR.PATCH: PATCH збільшують після сумісного виправлення, "
    "MINOR - після сумісної нової функції, MAJOR - після несумісної зміни API "
    "[[Semantic Versioning#Правила]]."
)

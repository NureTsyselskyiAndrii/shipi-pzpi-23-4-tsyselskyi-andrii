"""Готові відповіді агентів для тестів."""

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
    "design_notes": ["push у main", "один job test"],
    "assumptions": ["є extras test"],
}
UNPINNED = {
    **GOOD,
    "workflow_yaml": GOOD_YAML.replace("actions/checkout@v4", "actions/checkout@main"),
}
SEC = {
    "least_privilege_permissions": True,
    "findings": [
        {
            "category": "supply_chain",
            "severity": "low",
            "issue": "теги замість SHA",
            "recommendation": "закріпити SHA",
        }
    ],
}
SEC_HIGH = {
    "least_privilege_permissions": False,
    "findings": [
        {
            "category": "permissions",
            "severity": "high",
            "issue": "write-all",
            "recommendation": "contents: read",
        }
    ],
}
COST_REVIEW = {
    "estimated_minutes_per_run": 4,
    "findings": [
        {
            "impact": "low",
            "issue": "немає path filters",
            "recommendation": "paths: src/**",
        }
    ],
}
APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {"decision": "REVISE", "comments": ["обмеж permissions"]}

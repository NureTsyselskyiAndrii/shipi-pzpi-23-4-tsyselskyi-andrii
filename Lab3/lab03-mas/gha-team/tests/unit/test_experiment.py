"""Базова лінія, метрики експерименту і сліпа оцінка на підмінній моделі."""

import asyncio

from app.agent import build_workflow
from app.baseline import build_solo_agent
from eval.blind import anonymize, build_blind_set
from eval.run_experiment import experiment
from tests.fixtures import (
    APPROVE,
    COST,
    COST_REVIEW,
    GOOD,
    LEAD,
    SEC,
    SEC_HIGH,
    SECURITY,
    WRITER,
)
from tests.scripted import ScriptedLlm


def test_team_and_solo_share_metrics():
    team_model = ScriptedLlm(
        model="scripted",
        script={WRITER: [GOOD], SECURITY: [SEC], COST: [COST_REVIEW], LEAD: [APPROVE]},
    )
    solo_model = ScriptedLlm(
        model="scripted",
        script={
            "whole DevOps team": [
                {"draft": GOOD, "security_review": SEC_HIGH, "cost_review": COST_REVIEW}
            ]
        },
    )
    rows = asyncio.run(
        experiment(
            {"team": build_workflow(team_model), "solo": build_solo_agent(solo_model)},
            [
                {
                    "id": "R1",
                    "request": "CI для Python-бібліотеки з pytest на push у main.",
                }
            ],
            pause=0,
        )
    )
    team, solo = rows
    assert (team["system"], solo["system"]) == ("team", "solo")
    assert team["yaml_issues"] == solo["yaml_issues"] == 0
    assert team["stop_reason"] == "approved" and solo["stop_reason"] == "single call"
    assert solo["security_high"] == 1 and solo["llm_calls"] == 1
    assert team["llm_calls"] == 4 and team["pinned_actions"] == 2


def test_blind_set_hides_system(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    for system in ("team", "solo"):
        (reports / f"R1_{system}.md").write_text(
            f"# W\n\n## Workflow\n{system}\n\n## Рішення\nAPPROVE після 2 чернеток\n",
            encoding="utf-8",
        )
    key = build_blind_set(reports, tmp_path / "blind")
    assert sorted(key["R1"].values()) == ["solo", "team"]
    for label in "AB":
        text = (tmp_path / "blind" / f"R1_{label}.md").read_text(encoding="utf-8")
        assert "## Рішення" not in text and "чернеток" not in text
    assert anonymize("a\n## Рішення\nb\n") == "a\n"

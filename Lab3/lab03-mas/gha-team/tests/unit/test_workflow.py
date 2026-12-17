"""Тести оркестрації графа на підмінній моделі."""

import asyncio

from app.agent import build_workflow
from app.nodes import MAX_DRAFTS
from run_cli import is_rejected, run_once
from tests.fixtures import (
    APPROVE,
    COST,
    COST_REVIEW,
    GOOD,
    LEAD,
    REQUEST,
    REVISE,
    SEC,
    SECURITY,
    UNPINNED,
    WRITER,
)
from tests.scripted import ScriptedLlm


def run(script, request=REQUEST):
    model = ScriptedLlm(model="scripted", script=script)
    return asyncio.run(run_once(build_workflow(model), request)), model


def test_approved_on_first_round():
    result, model = run(
        {WRITER: [GOOD], SECURITY: [SEC], COST: [COST_REVIEW], LEAD: [APPROVE]}
    )
    state = result["state"]
    assert state["stop_reason"] == "approved" and state["drafts"] == 1
    assert "## Безпека" in state["report"] and state["workflow_file"].startswith(
        "name: CI"
    )
    assert sorted(model.calls) == sorted([WRITER, SECURITY, COST, LEAD])
    routes = [
        (s["node"].split("@")[0], s["route"]) for s in result["trace"] if s["route"]
    ]
    assert routes == [("intake", "ok"), ("yaml_check", "ok"), ("gate", "publish")]
    assert not is_rejected(result)


def test_reviewers_run_in_parallel_branches_and_join():
    result, _ = run(
        {WRITER: [GOOD], SECURITY: [SEC], COST: [COST_REVIEW], LEAD: [APPROVE]}
    )
    nodes = [s["node"].split("@")[0] for s in result["trace"]]
    join = nodes.index("reviews")
    assert {"security_reviewer", "cost_reviewer"} <= set(nodes[:join])
    assert nodes.index("devops_lead") > join


def test_revise_loop_then_approve():
    result, model = run(
        {
            WRITER: [GOOD, GOOD],
            SECURITY: [SEC],
            COST: [COST_REVIEW],
            LEAD: [REVISE, APPROVE],
        }
    )
    assert (
        result["state"]["drafts"] == 2 and result["state"]["stop_reason"] == "approved"
    )
    assert model.calls.count(WRITER) == 2 and model.calls.count(SECURITY) == 2


def test_feedback_reaches_writer_instruction():
    result, _ = run(
        {
            WRITER: [GOOD, GOOD],
            SECURITY: [SEC],
            COST: [COST_REVIEW],
            LEAD: [REVISE, APPROVE],
        }
    )
    assert result["state"]["feedback"] == "обмеж permissions"


def test_loop_is_bounded():
    result, model = run(
        {WRITER: [GOOD], SECURITY: [SEC], COST: [COST_REVIEW], LEAD: [REVISE]}
    )
    assert result["state"]["stop_reason"] == "max_drafts"
    assert model.calls.count(LEAD) == MAX_DRAFTS
    assert model.calls.count(WRITER) == MAX_DRAFTS


def test_unpinned_yaml_goes_back_without_reviewers():
    result, model = run(
        {
            WRITER: [UNPINNED, GOOD],
            SECURITY: [SEC],
            COST: [COST_REVIEW],
            LEAD: [APPROVE],
        }
    )
    assert model.calls[:2] == [WRITER, WRITER]
    assert result["state"]["check_history"] == [1, 0]
    assert result["state"]["stop_reason"] == "approved"


def test_lead_approval_cannot_override_failed_check():
    result, model = run(
        {WRITER: [UNPINNED], SECURITY: [SEC], COST: [COST_REVIEW], LEAD: [APPROVE]}
    )
    state = result["state"]
    assert model.calls.count(WRITER) == MAX_DRAFTS
    assert model.calls.count(LEAD) == 1  # рецензенти лише на останній спробі
    assert state["stop_reason"] == "max_drafts"
    assert "Порушення детермінованої перевірки" in state["report"]


def test_short_request_is_rejected_without_llm():
    model = ScriptedLlm(model="scripted", script={})
    result = asyncio.run(run_once(build_workflow(model), "CI"))
    assert model.calls == []
    assert is_rejected(result)
    assert result["final_text"].startswith("Запит відхилено")


def test_writer_sees_request_in_every_revision():
    """Регресія ЛР 3: на доопрацюванні pipeline_writer отримував лише feedback
    і писав workflow для іншого завдання (R2: Docker-образ -> CI для Node.js)."""
    from app.agents import build_agents

    instruction = build_agents("scripted")["writer"].instruction
    assert isinstance(instruction, str)
    assert "{request}" in instruction
    assert "{feedback?}" in instruction


def test_reviewers_and_lead_see_request():
    """Регресія ЛР 3: cost_reviewer радив замінити щоденний cron на щотижневий, а
    devops_lead передавав це автору, бо жоден із них не бачив вимог запиту (R3)."""
    from app.agents import build_agents

    agents = build_agents("scripted")
    for name in ("security", "cost", "lead"):
        instruction = agents[name].instruction
        assert isinstance(instruction, str)
        assert "{request}" in instruction, name

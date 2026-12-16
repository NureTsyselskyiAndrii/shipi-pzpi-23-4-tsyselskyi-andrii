"""Тести циклу без звернень до API: рішення моделі підміняє сценарій."""

from agent.errors import DecisionError, FatalLLMError, TransientLLMError
from agent.loop import run_agent


def scripted(decisions):
    queue = iter(decisions)

    def decide(goal, observations, step, max_steps):
        item = next(queue)
        if isinstance(item, Exception):
            raise item
        return item

    return decide


def run(goal, decide, **kwargs):
    return run_agent(goal, decide=decide, retry_delay=0, verbose=False, **kwargs)


def test_lookup_then_finish():
    decide = scripted([
        {"action": "lookup_owasp_risk", "arguments": {"risk": "a05"},
         "decision_summary": "Потрібні дані про A05."},
        {"action": "finish", "arguments": {"answer": "A05:2025 - Injection."},
         "decision_summary": "Даних достатньо."},
    ])
    state = run("Що таке A05?", decide)
    assert state.stop_reason == "finish"
    assert state.llm_calls == 2
    assert state.actions == 1
    assert state.observations[0].startswith("a05:")
    assert [r["action"] for r in state.trace] == ["lookup_owasp_risk", "finish"]


def test_type_c_three_lookups():
    decide = scripted([
        {"action": "lookup_owasp_risk", "arguments": {"risk": risk}} for risk in ("a10", "a09", "a08")
    ] + [{"action": "finish", "arguments": {"answer": "Порівняння A08-A10."}}])
    state = run("Порівняй три ризики з найвищими номерами в рейтингу", decide)
    assert state.stop_reason == "finish"
    assert state.step == 4
    assert [o[:3] for o in state.observations] == ["a10", "a09", "a08"]


def test_both_actions_are_dispatched():
    decide = scripted([
        {"action": "lookup_owasp_risk", "arguments": {"risk": "a03"}},
        {"action": "suggest_control", "arguments": {"risk": "a03"}},
        {"action": "finish", "arguments": {"answer": "SBOM ..."}},
    ])
    state = run("Що таке A03 і як від нього захиститися?", decide)
    assert state.actions == 2
    assert state.observations[1].startswith("a03 controls")


def test_stops_at_max_steps():
    def endless(goal, observations, step, max_steps):
        return {"action": "lookup_owasp_risk", "arguments": {"risk": "a01"}}

    state = run("Зациклитися", endless, max_steps=3)
    assert state.stop_reason == "max_steps"
    assert state.step == 3
    assert state.llm_calls == 3


def test_repeated_action_becomes_error_observation():
    state = run("Порівняй a01 і a04", scripted([
        {"action": "lookup_owasp_risk", "arguments": {"risk": "a01"}},
        {"action": "lookup_owasp_risk", "arguments": {"risk": "A01:2025"}},
        {"action": "lookup_owasp_risk", "arguments": {"risk": "a04"}},
        {"action": "finish", "arguments": {"answer": "a01 і a04"}},
    ]))
    assert state.stop_reason == "finish"
    assert state.actions == 2                      # повтор не виконано
    assert state.observations[1].startswith("ERROR: repeated action")


def test_invalid_action_becomes_observation():
    decide = scripted([
        {"action": "rm_rf", "arguments": {}},
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run("Тест", decide)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert state.trace[0]["action"] == "rejected"
    assert state.stop_reason == "finish"


def test_invalid_json_becomes_observation():
    decide = scripted([
        DecisionError("invalid JSON from model: Expecting value"),
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run("Тест", decide)
    assert state.observations[0].startswith("ERROR: invalid JSON")
    assert state.stop_reason == "finish"


def test_transient_error_is_retried_within_step():
    decide = scripted([
        TransientLLMError("model temporarily unavailable (503)"),
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run("Тест", decide)
    assert state.stop_reason == "finish"
    assert state.step == 1
    assert state.llm_calls == 2
    assert state.trace[0]["llm_errors"] == ["model temporarily unavailable (503)"]


def test_stops_at_max_llm_calls():
    def overloaded(goal, observations, step, max_steps):
        raise TransientLLMError("model temporarily unavailable (503)")

    state = run("Тест", overloaded, max_llm_calls=3)
    assert state.stop_reason == "max_llm_calls"
    assert state.llm_calls == 3
    assert state.step == 1


def test_fatal_error_stops_agent():
    decide = scripted([FatalLLMError("429 RESOURCE_EXHAUSTED: GenerateRequestsPerDay")])
    state = run("Тест", decide)
    assert state.stop_reason == "llm_unavailable"
    assert state.llm_calls == 1
    assert "модель недоступна" in state.final_answer

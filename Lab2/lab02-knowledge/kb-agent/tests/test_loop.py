"""Цикл агента з базою знань без звернень до LLM: рішення задає сценарій."""

from agent.errors import FatalLLMError, TransientLLMError
from agent.loop import MAX_OBSERVATION_CHARS, run_agent
from kb.indexer import index_vault
from kb.tools import KnowledgeTools


def scripted(decisions):
    queue = iter(decisions)

    def decide(goal, observations, step, max_steps):
        item = next(queue)
        if isinstance(item, Exception):
            raise item
        return item

    return decide


def run(goal, tools, decide, **kwargs):
    return run_agent(goal, tools, decide=decide, retry_delay=0, verbose=False, **kwargs)


def test_search_read_finish(tools):
    decide = scripted([
        {"action": "search_knowledge", "arguments": {"query": "структура ADR"}},
        {"action": "read_note", "arguments": {"path": "Архітектура/ADR.md"}},
        {"action": "finish", "arguments": {"answer": "Title, Status, Context ... [[ADR]]"}},
    ])
    state = run("Які розділи має ADR?", tools, decide)
    assert state.stop_reason == "finish" and state.llm_calls == 3 and state.actions == 2
    assert state.observations[0].startswith("<fragment")
    assert state.observations[1].startswith("<note")


def test_rejected_action_becomes_observation(tools):
    decide = scripted([
        {"action": "delete_note", "arguments": {"path": "Процес/Scrum.md"}},
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run("Тест", tools, decide)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert state.trace[0]["action"] == "rejected"
    assert (tools.vault / "Процес" / "Scrum.md").exists()


def test_max_steps(tools):
    def endless(*_):
        return {"action": "search_knowledge", "arguments": {"query": "Scrum"}}

    state = run("Цикл", tools, endless, max_steps=3)
    assert state.stop_reason == "max_steps" and state.step == 3


def test_transient_error_is_retried_and_counted(tools):
    decide = scripted([
        TransientLLMError("model temporarily unavailable (503)"),
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run("Тест", tools, decide)
    assert state.stop_reason == "finish" and state.step == 1 and state.llm_calls == 2


def test_fatal_error_stops_agent(tools):
    state = run("Тест", tools, scripted([FatalLLMError("429 GenerateRequestsPerDay")]))
    assert state.stop_reason == "llm_unavailable" and state.llm_calls == 1


def test_long_observation_is_truncated(vault, store):
    long_note = vault / "Процес" / "Довга.md"
    long_note.write_text("---\ntags: [процес]\n---\n# Довга\n\n## Текст\n\n"
                         + "дуже довгий текст " * 800 + "\n[[Scrum]]\n", encoding="utf-8")
    index_vault(vault, store)
    tools = KnowledgeTools(store, vault, max_note_chars=50_000)
    decide = scripted([
        {"action": "read_note", "arguments": {"path": "Довга"}},
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run("Тест", tools, decide)
    assert len(state.observations[0]) <= MAX_OBSERVATION_CHARS + len("\n[...truncated]")
    assert state.observations[0].endswith("[...truncated]")


def test_repeated_search_is_rejected(tools):
    search = {"action": "search_knowledge", "arguments": {"query": "Scrum"}}
    decide = scripted([search, {"action": "search_knowledge",
                                "arguments": {"query": " scrum "}},
                       {"action": "finish", "arguments": {"answer": "ok"}}])
    state = run_agent("Тест", tools, decide=decide, verbose=False)
    assert state.actions == 1
    assert "already done at step 1" in state.observations[1]


def test_invented_citation_is_rejected(tools):
    decide = scripted([
        {"action": "search_knowledge", "arguments": {"query": "спринт Scrum"}},
        {"action": "finish", "arguments": {"answer": "Факт [[Вигадана нотатка#Розділ]]."}},
        {"action": "finish", "arguments": {"answer": "Факт [[Scrum]]."}},
    ])
    state = run_agent("Тест", tools, decide=decide, verbose=False)
    assert "citations not found" in state.observations[1]
    assert state.final_answer == "Факт [[Scrum]]." and state.stop_reason == "finish"

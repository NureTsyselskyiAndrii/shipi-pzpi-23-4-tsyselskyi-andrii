"""Тести обробників Gradio як звичайних функцій, без браузера і сервера.

uv run --group gradio pytest tests/test_gradio.py
"""

import pytest

gr = pytest.importorskip("gradio", reason="потрібна група залежностей gradio")

from gradio_app import Handlers, build_app  # noqa: E402
from tests.fixtures import GOOD_YAML, QUESTION, REQUEST, UNPINNED_YAML  # noqa: E402


@pytest.fixture
def handlers(service) -> Handlers:
    return Handlers(service)


def team_run(handlers: Handlers):
    """Останній стан генератора: журнал, лічильник, кнопка, запуск, підсумок, звіт, YAML…"""
    *progress, last = handlers.run_team(REQUEST, 0)
    return progress, last


def test_app_has_three_tabs(service):
    tabs = [b.label for b in build_app(service).blocks.values() if isinstance(b, gr.Tab)]
    assert tabs == ["Питання до бази знань", "Команда агентів", "Історія і метрики"]


def test_answer_with_sources_and_rating(handlers, service):
    box, chat, asked, run_ids = handlers.ask(QUESTION, [], 0, {})
    assert (box, asked, chat[0]["role"]) == ("", 1, "user")
    assert "[Semantic Versioning#Правила](obsidian://open?vault=se-handbook" in chat[1]["content"]
    assert chat[2]["metadata"]["title"].startswith("Фрагмент ")
    event = gr.LikeData(None, {"index": 1, "value": "", "liked": True})
    handlers.rate_answer(run_ids, event)
    assert service.history.summary()["positive_share"] == 1.0


def test_team_run_streams_progress(handlers):
    progress, last = team_run(handlers)
    assert len(progress) > 5 and "Рецензент безпеки" in progress[-1][0]
    log, runs, button, run, summary, report, workflow, *_ = last
    assert log.startswith("**Готово**") and runs == 1 and button["interactive"]
    assert "схвалено" in summary and "#### Безпека" in report and workflow == run.workflow


def test_invalid_yaml_blocks_files_and_save(handlers):
    run = team_run(handlers)[1][3]
    text, *buttons = handlers.check(run, UNPINNED_YAML, "Іваненко", True, {})
    assert "YAML не пройшов перевірку" in text
    assert [b["interactive"] for b in buttons] == [False, False, False]
    text, *buttons = handlers.check(run, GOOD_YAML, "Іваненко", True, {})
    assert "YAML пройшов перевірку" in text
    assert [b["interactive"] for b in buttons] == [True, True, True]


def test_save_needs_confirmation_and_happens_once(handlers, service):
    run = team_run(handlers)[1][3]
    for reviewer, confirmed in (("Іваненко", False), ("", True)):
        assert not handlers.check(run, GOOD_YAML, reviewer, confirmed, {})[3]["interactive"]
        text, saved, _ = handlers.save(run, GOOD_YAML, reviewer, confirmed, {})
        assert "Не збережено" in text and saved == {}
    text, saved, button = handlers.save(run, GOOD_YAML, "Іваненко", True, {})
    assert "Збережено: Inbox/" in text and not button["interactive"]
    handlers.save(run, GOOD_YAML, "Іваненко", True, saved)  # повторний запис ігнорується
    assert len(list((service.vault / "Inbox").glob("*.md"))) == 1


def test_limits_and_errors(handlers, service, monkeypatch):
    (message, runs, *_), *rest = handlers.run_team(REQUEST, 10)
    assert "Ліміт 10 запусків" in message and runs == 10 and not rest
    assert handlers.ask(QUESTION, [], 30, {})[1] == []

    def fail(request, on_event=None):
        raise RuntimeError("429 RESOURCE_EXHAUSTED GenerateRequestsPerDay")

    monkeypatch.setattr(service, "run_team", fail)
    assert "щодоби" in team_run(handlers)[1][0]


def test_history(handlers):
    assert handlers.history()[1] is None
    team_run(handlers)
    totals, frame, export = handlers.history()
    assert "| 1 | 4" in totals and list(frame["Тип"]) == ["команда"] and export["interactive"]

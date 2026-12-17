"""Тести інтерфейсу Streamlit без браузера (streamlit.testing.v1.AppTest)."""

import importlib

from streamlit.testing.v1 import AppTest

from tests.fixtures import QUESTION, REQUEST, UNPINNED_YAML

APP = "../streamlit_app.py"  # шлях рахується від файла тесту
SAVE = "Зберегти в Obsidian (Inbox)"


def start(service) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["service"] = service  # підмінний сервіс замість Gemini
    return at.run()


def run_team(at: AppTest) -> AppTest:
    at.text_area[0].input(REQUEST)
    at.button[0].click().run()  # кнопка форми «Запустити команду»
    assert not at.exception
    return at


def button(at: AppTest, label: str):
    return next(b for b in at.button if b.label == label)


def test_three_tabs_and_no_errors(service):
    at = start(service)
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Питання до бази знань",
        "Команда агентів",
        "Історія і метрики",
    ]
    assert "6 Розгортання" in at.sidebar.caption[0].value


def test_chat_answer_with_sources(service):
    at = start(service)
    at.chat_input[0].set_value(QUESTION).run()
    assert not at.exception
    assistant = [m for m in at.chat_message if m.name == "assistant"]
    text = assistant[-1].markdown[0].value
    assert "[Semantic Versioning#Правила](obsidian://open?vault=se-handbook" in text
    assert "Фрагменти, знайдені агентом" in text
    at.chat_input[0].set_value("А що з комітами?").run()  # історія чату зберігається
    assert len([m for m in at.chat_message if m.name == "user"]) == 2


def test_team_run_yaml_check_and_human_approval(service):
    at = run_team(start(service))
    assert any("Готово" in s.label for s in at.status)  # хід роботи агентів
    report = next(md.value for md in at.markdown if "#### Безпека" in md.value)
    assert "[Semantic Versioning#Правила](obsidian://open?vault=se-handbook" in report
    assert "\n# " not in report  # заголовки звіту понижено
    assert any("YAML пройшов перевірку" in s.value for s in at.success)
    assert button(at, SAVE).disabled  # без підтвердження зберегти не можна
    at.text_input[0].input("Іваненко").run()
    assert button(at, SAVE).disabled  # ім'я є, позначки немає
    at.checkbox[0].check().run()
    button(at, SAVE).click().run()
    assert any("Збережено: Inbox/" in s.value for s in at.success)
    assert len(list((service.vault / "Inbox").glob("*.md"))) == 1
    assert button(at, SAVE).disabled  # повторно той самий запуск не зберігається
    assert service.history.summary()["saved"] == 1


def test_invalid_yaml_edit_blocks_save(service):
    at = run_team(start(service))
    run_id = at.session_state["last_run"].run_id
    at.text_area(key=f"yaml_{run_id}").input(UNPINNED_YAML).run()
    assert any("YAML не пройшов перевірку" in e.value for e in at.error)
    at.text_input[0].input("Іваненко")
    at.checkbox[0].check().run()
    assert button(at, SAVE).disabled
    assert not (service.vault / "Inbox").exists()


def test_team_run_limit(service):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["service"] = service
    at.session_state["team_runs"] = 10
    at.run()
    assert at.button[0].disabled
    assert any("Ліміт 10 запусків" in i.value for i in at.info)


def test_history_tab_shows_runs(service):
    at = run_team(start(service))
    at.chat_input[0].set_value(QUESTION).run()
    table = at.dataframe[0].value
    assert table.shape[0] == 2
    assert list(table["Тип"]) == ["питання", "команда"]  # новіші зверху, назви українською
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Запусків"] == "2"  # вкладка історії
    assert metrics["Запусків команди в сесії"] == "1 / 10"  # бічна панель


def test_missing_configuration_is_reported(monkeypatch):
    # .env читається під час першого імпорту kb.config; без цього рядка застосунок
    # прочитав би його вже після delenv, і результат залежав би від порядку тестів
    importlib.import_module("kb.config")
    monkeypatch.delenv("OBSIDIAN_VAULT", raising=False)
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert "Не вдалося запустити сервіс" in at.error[0].value


def test_quota_message_tells_how_long_to_wait(service, monkeypatch):
    for detail, expected in (("PerMinutePerProject", "за хвилину"), ("PerDay", "щодоби")):

        def fail(request, on_event=None, detail=detail):
            raise RuntimeError(f"429 RESOURCE_EXHAUSTED GenerateRequests{detail}")

        monkeypatch.setattr(service, "run_team", fail)
        at = run_team(start(service))
        assert any(expected in e.value for e in at.error), detail

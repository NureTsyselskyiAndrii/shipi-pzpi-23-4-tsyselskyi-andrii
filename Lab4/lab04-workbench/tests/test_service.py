"""Сервіс без мережі: підмінні моделі, лексичні ембединги, тимчасові БД."""

import pytest

from app.agent import build_workflow
from tests.fixtures import ANSWER, QUESTION, REQUEST, UNPINNED_YAML, WRITER
from workbench.service import WorkbenchService, build_service
from workbench.storage import HistoryStore


def test_team_gets_knowledge_base_context(service, team_model):
    events = []
    run = service.run_team(REQUEST, on_event=events.append)
    state = run.result.state
    assert state["kb_context"].startswith("<fragment")
    assert any(e["node"].startswith("retrieve_context") for e in events)
    # Фрагменти бази знань потрапили в інструкцію автора workflow
    writer_instruction = team_model.instructions[team_model.calls.index(WRITER)]
    assert state["kb_context"].split("\n")[0] in writer_instruction
    assert run.kb_sources and run.kb_sources[0]["url"].startswith("obsidian://open?vault=")
    assert run.stop_reason == "approved" and run.file_name == "ci.yml"
    assert run.workflow.startswith("name: CI")
    row = service.history.get(run.run_id)
    assert row["kind"] == "team" and row["stop_reason"] == "approved"


def test_team_works_without_or_with_broken_knowledge_base(tmp_path, team_model, kb_model):
    def broken(query: str) -> str:
        raise ConnectionError("chroma is down")

    for kb_search, expected in ((None, "no knowledge base"), (broken, "ConnectionError")):
        service = WorkbenchService(
            build_workflow(team_model, kb_search), None, HistoryStore(tmp_path / "h.db")
        )
        run = service.run_team(REQUEST)
        assert run.result.state["kb_context"].startswith("NOT_FOUND")
        assert expected in run.result.state["kb_context"]
        assert run.stop_reason == "approved" and run.kb_sources == []


def test_short_request_is_rejected_without_llm(service, team_model):
    run = service.run_team("CI")
    assert run.rejected and run.stop_reason == "rejected"
    assert team_model.calls == []
    assert "Запит відхилено" in run.result.final_text
    assert service.history.get(run.run_id)["stop_reason"] == "rejected"


def test_ask_returns_verified_sources(service):
    answer = service.ask(QUESTION)
    assert answer.text == ANSWER
    assert answer.invalid_citations == []
    labels = [s["label"] for s in answer.sources]
    assert "Semantic Versioning#Правила" in labels
    source = answer.sources[labels.index("Semantic Versioning#Правила")]
    assert source["url"] == (
        "obsidian://open?vault=se-handbook&file="
        "%D0%A0%D0%B5%D0%BB%D1%96%D0%B7%D0%B8/Semantic%20Versioning.md"
    )
    assert "MAJOR.MINOR.PATCH" in source["text"] or "PATCH" in source["text"]
    assert "[Semantic Versioning#Правила](obsidian://open?vault=se-handbook" in answer.linked_text
    assert service.history.get(answer.run_id)["kind"] == "ask"


def test_unconfirmed_citation_is_flagged(service, kb_model):
    kb_model.answer = "Деплой лише з тегу [[Release policy#Теги]] [[Semantic Versioning]]."
    answer = service.ask(QUESTION)
    assert answer.invalid_citations == ["Release policy#Теги"]  # нотатку не знаходили


def test_yaml_check_before_download(service):
    run = service.run_team(REQUEST)
    assert service.check_yaml(run.workflow).ok
    artifact = service.export_workflow(run, run.workflow)
    assert artifact.path == ".github/workflows/ci.yml" and artifact.zip_bytes
    bad = service.check_yaml(UNPINNED_YAML)
    assert not bad.ok and "рухомого посилання 'main'" in bad.issues[0]
    assert bad.facts["pinned_actions"] == 1 and bad.facts["actions"] == 2
    assert not service.check_yaml("   ").ok
    assert not service.check_yaml("x" * 100_001).ok
    with pytest.raises(ValueError):
        service.export_workflow(run, UNPINNED_YAML)


def test_save_requires_confirmation_reviewer_and_valid_yaml(service, vault):
    run = service.run_team(REQUEST)
    with pytest.raises(PermissionError):
        service.save_workflow(run, "Іваненко", run.workflow, confirmed=False)
    with pytest.raises(ValueError):
        service.save_workflow(run, "  ", run.workflow, confirmed=True)
    with pytest.raises(ValueError):
        service.save_workflow(run, "Іваненко", UNPINNED_YAML, confirmed=True)
    assert not (vault / "Inbox").exists()  # жодна відмова нічого не записала
    edited = run.workflow.replace("timeout-minutes: 15", "timeout-minutes: 10")
    path = service.save_workflow(run, "Іваненко", edited, confirmed=True)
    assert path.parent == vault.resolve() / "Inbox"
    text = path.read_text(encoding="utf-8")
    assert 'approved_by: "Іваненко"' in text and "timeout-minutes: 10" in text
    assert "відредаговано людиною" in text
    assert service.history.get(run.run_id)["saved_path"] == f"Inbox/{path.name}"


def test_env_file_is_loaded_before_key_check(monkeypatch, tmp_path):
    """Регресія: ключ перевіряли до завантаження .env, і робочий режим не запускався."""
    import sys

    import dotenv

    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OBSIDIAN_VAULT", str(tmp_path / "missing"))
    monkeypatch.setattr(
        dotenv, "load_dotenv", lambda *a, **k: monkeypatch.setenv("GEMINI_API_KEY", "test")
    )
    monkeypatch.delitem(sys.modules, "kb.config", raising=False)
    with pytest.raises(RuntimeError, match="Сховище не знайдено"):  # ключ уже знайдено
        build_service()


def test_tag_is_case_insensitive_and_unknown_tag_gives_hint(kb_tools):
    tag = kb_tools.store.all_tags()[0]
    assert "<fragment" in kb_tools.search_knowledge("правила версій", tag.upper())
    assert "unknown tag" in kb_tools.search_knowledge("правила версій", "Немає такого")


def test_agents_see_request():
    """Регресія ЛР 3: рецензент без запиту радив змінити розклад чи версії з вимог."""
    from app.agents import build_agents

    for name, agent in build_agents("scripted").items():
        assert "{request}" in agent.instruction, name


def test_sha_written_by_model_goes_back_to_writer():
    """Регресія: SHA з пам'яті моделі має правильний формат, але такого коміту немає."""
    from app.nodes import sha_from_memory, workflow_issues

    sha = "b4ffde65f46336ab88ed53be6582183b734de105"
    text = (
        "on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"
        f"      - uses: actions/checkout@{sha}\n"
    )
    assert workflow_issues(text) == []  # людина може вставити перевірений SHA
    assert "не перевірено" in sha_from_memory(text)[0]
    assert sha_from_memory(text.replace(sha, "v4")) == []


@pytest.mark.parametrize(
    ("top", "job", "step", "expected"),
    [
        ("none", "", "actions/checkout@v4", "Недійсне значення"),
        ("{contents: all}", "", "actions/checkout@v4", "Недійсне значення"),
        ("{contents: read}", "", "AWS", "id-token: write"),
        ("{id-token: write}", "    permissions: {}\n", "AWS", "id-token: write"),
        ("{id-token: write, contents: read}", "", "AWS", None),
        ("{id-token: write, pages: write}", "", "actions/deploy-pages@v4", "environment"),
        ("read-all", "", "actions/checkout@v4", None),
    ],
    ids=["none", "all", "oidc-missing", "oidc-in-job", "oidc-ok", "pages-env", "read-all"],
)
def test_token_permissions_are_checked(top, job, step, expected):
    """Помилки зі справжніх запусків: форма правильна, але workflow не працюватиме."""
    from app.nodes import workflow_issues

    aws = "aws-actions/configure-aws-credentials@v4\n        with: {role-to-assume: r}"
    issues = workflow_issues(
        f"on: push\npermissions: {top}\njobs:\n  a:\n    runs-on: ubuntu-latest\n{job}"
        f"    steps:\n      - uses: {aws if step == 'AWS' else step}\n"
    )
    assert (issues == []) if expected is None else any(expected in i for i in issues)

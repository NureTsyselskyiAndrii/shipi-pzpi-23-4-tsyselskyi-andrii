"""Сервісний шар: сценарії використання робочого місця без залежності від інтерфейсу."""

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from app.nodes import clean_yaml, workflow_facts, workflow_issues

from .exporters import (
    save_to_vault,
    to_vault_note,
    to_workflow_zip,
    workflow_file_name,
    workflow_path,
)
from .runner import OnEvent, RunResult, run_agent
from .storage import HistoryStore

FRAGMENT = re.compile(
    r'<fragment source="\[\[([^\]]+)\]\]" path="([^"]+)"[^>]*>\n?(.*?)\n?</fragment>', re.S
)
NOTE = re.compile(r'<note source="\[\[([^\]]+)\]\]" path="([^"]+)"')
CITATION = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")  # [[Нотатка#Розділ|псевдонім]]
MAX_YAML_CHARS = 100_000
MAX_REVIEWER_CHARS = 100


def link_citations(text: str, sources: list[dict]) -> str:
    """[[Нотатка#Розділ]] -> посилання obsidian://, якщо джерело справді знайдено."""
    urls = {s["label"]: s["url"] for s in sources}
    return CITATION.sub(
        lambda m: f"[{m.group(1)}]({urls[m.group(1)]})" if m.group(1) in urls else m.group(0),
        text,
    )


@dataclass
class Answer:
    run_id: str
    text: str
    sources: list[dict]  # [{"label", "path", "url", "text"}]
    invalid_citations: list[str]
    result: RunResult

    @property
    def linked_text(self) -> str:
        """Посилання у відповіді відкривають нотатку в застосунку Obsidian."""
        return link_citations(self.text, self.sources)


@dataclass
class YamlCheck:
    issues: list[str]
    facts: dict

    @property
    def ok(self) -> bool:
        return not self.issues


@dataclass
class Artifact:
    file_name: str  # ci.yml
    path: str  # .github/workflows/ci.yml
    yaml: str
    zip_bytes: bytes


@dataclass
class TeamRun:
    run_id: str
    request: str
    draft: dict
    workflow: str  # YAML, який повернула команда
    file_name: str
    report: str
    kb_sources: list[dict]
    result: RunResult

    @property
    def rejected(self) -> bool:
        return not self.draft

    @property
    def stop_reason(self) -> str:
        return self.result.state.get("stop_reason") or ("rejected" if self.rejected else "")

    @property
    def linked_report(self) -> str:
        return link_citations(self.report, self.kb_sources)


class WorkbenchService:
    def __init__(
        self,
        team_agent,
        kb_agent,
        history: HistoryStore,
        vault: Path | None = None,
        vault_name: str = "",
    ):
        self.team_agent, self.kb_agent = team_agent, kb_agent
        self.history, self.vault, self.vault_name = history, vault, vault_name

    def obsidian_url(self, path: str) -> str:
        """URI, що відкриває нотатку в застосунку Obsidian."""
        return f"obsidian://open?vault={quote(self.vault_name)}&file={quote(path)}"

    def sources(self, text: str) -> list[dict]:
        """Джерела з результатів інструментів (а не з тексту моделі)."""
        found: dict[str, dict] = {}
        for label, path, body in FRAGMENT.findall(text):
            found.setdefault(label, {"label": label, "path": path, "text": body.strip()})
        for label, path in NOTE.findall(text):
            found.setdefault(label, {"label": label, "path": path, "text": ""})
        return [{**s, "url": self.obsidian_url(s["path"])} for s in found.values()]

    # UC1 ------------------------------------------------------------------
    def ask(self, question: str, on_event: OnEvent | None = None) -> Answer:
        question = question.strip()
        if not question:
            raise ValueError("question is empty")
        result = run_agent(self.kb_agent, question, on_event)
        sources = self.sources("\n".join(result.tool_outputs))
        found = {s["label"] for s in sources}
        known_notes = {label.split("#")[0] for label in found}
        cited = CITATION.findall(result.final_text)
        invalid = sorted(
            {c for c in cited if c not in found and c.split("#")[0] not in known_notes}
        )
        run_id = self.history.add(
            "ask",
            question,
            result.final_text,
            sum(result.llm_calls.values()),
            result.tokens,
            result.seconds,
            details={"sources": sorted(found), "invalid": invalid},
        )
        return Answer(run_id, result.final_text, sources, invalid, result)

    # UC2 ------------------------------------------------------------------
    def run_team(self, request: str, on_event: OnEvent | None = None) -> TeamRun:
        result = run_agent(self.team_agent, request, on_event)
        state = result.state
        draft = state.get("draft") or {}
        workflow = state.get("workflow_file") or (
            clean_yaml(draft.get("workflow_yaml", "")) if draft else ""
        )
        report = state.get("report") or result.final_text
        kb_sources = self.sources(state.get("kb_context", ""))
        stop_reason = state.get("stop_reason") or ("rejected" if not draft else "")
        run_id = self.history.add(
            "team",
            request,
            report,
            sum(result.llm_calls.values()),
            result.tokens,
            result.seconds,
            stop_reason,
            details={
                "drafts": state.get("drafts"),
                "llm_calls": result.llm_calls,
                "kb_sources": [s["label"] for s in kb_sources],
                "format_issues": state.get("format_issues", []),
            },
        )
        return TeamRun(
            run_id,
            request,
            draft,
            workflow,
            workflow_file_name(draft.get("file_name")),
            report,
            kb_sources,
            result,
        )

    # Додаткова функція варіанта 15: перевірка YAML перед завантаженням -------
    def check_yaml(self, text: str) -> YamlCheck:
        if not text.strip():
            return YamlCheck(["Workflow порожній."], workflow_facts(""))
        if len(text) > MAX_YAML_CHARS:
            return YamlCheck([f"Файл довший за {MAX_YAML_CHARS} символів."], workflow_facts(""))
        return YamlCheck(workflow_issues(text), workflow_facts(text))

    # UC3 ------------------------------------------------------------------
    def export_workflow(self, run: TeamRun, yaml_text: str) -> Artifact:
        """Артефакт етапу; лише для YAML, що пройшов детерміновану перевірку."""
        check = self.check_yaml(yaml_text)
        if not check.ok:
            raise ValueError("workflow does not pass the YAML check: " + "; ".join(check.issues))
        text = clean_yaml(yaml_text)
        return Artifact(
            run.file_name,
            workflow_path(run.file_name),
            text,
            to_workflow_zip(text, run.file_name),
        )

    # UC4 ------------------------------------------------------------------
    def save_workflow(
        self, run: TeamRun, reviewer: str, yaml_text: str, *, confirmed: bool
    ) -> Path:
        """Людина підтвердила результат: workflow стає нотаткою бази знань (Inbox)."""
        if not self.vault:
            raise RuntimeError("vault is not configured")
        if not confirmed:
            raise PermissionError("explicit human confirmation is required")
        reviewer = reviewer.strip()
        if not reviewer:
            raise ValueError("reviewer name is required")
        if len(reviewer) > MAX_REVIEWER_CHARS:
            raise ValueError("reviewer name is too long")
        if run.rejected:
            raise ValueError("the team did not produce a workflow")
        artifact = self.export_workflow(run, yaml_text)  # та сама перевірка YAML
        note = to_vault_note(
            run_id=run.run_id,
            reviewer=reviewer,
            request=run.request,
            yaml_text=artifact.yaml,
            state=run.result.state,
            sources=[s["label"] for s in run.kb_sources],
            edited=artifact.yaml != run.workflow,
        )
        topic = textwrap.shorten(run.request.replace("/", "-"), 60, placeholder="")
        title = f"Workflow {Path(run.file_name).stem} {topic}"
        path = save_to_vault(self.vault, note, title)
        # шлях від кореня сховища: журнал експортують, тому імені користувача в ньому бути не має
        self.history.mark_saved(run.run_id, path.relative_to(self.vault).as_posix())
        return path

    # UC5 ------------------------------------------------------------------
    def rate(self, run_id: str, positive: bool) -> None:
        self.history.rate(run_id, int(positive))


def build_service() -> WorkbenchService:
    """Робоча конфігурація з .env: Gemini, Chroma, сховище Obsidian, SQLite."""
    import os

    import kb.config  # noqa: F401  завантажує .env; має бути до перевірки ключа
    from kb.tools import build_tools

    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise RuntimeError("Задайте GEMINI_API_KEY у файлі .env")

    from app.agent import build_workflow, gemini
    from app.kb_assistant import build_kb_assistant

    tools = build_tools()
    team = build_workflow(gemini(), kb_search=tools.search_knowledge)
    assistant = build_kb_assistant(gemini(), tools)
    history = HistoryStore(os.getenv("WORKBENCH_DB", "workbench.db"))
    return WorkbenchService(
        team,
        assistant,
        history,
        tools.vault,
        os.getenv("OBSIDIAN_VAULT_NAME", tools.vault.name),
    )

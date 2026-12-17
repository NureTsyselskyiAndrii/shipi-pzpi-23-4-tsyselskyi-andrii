"""Тексти, ліміти і форматування, спільні для інтерфейсів Streamlit і Gradio."""

import pandas as pd

from .service import Answer

MAX_TEAM_RUNS = 10  # захист квоти: запусків команди за сесію
MAX_QUESTIONS = 30  # питань до бази знань за сесію
SAVE_LABEL = "Зберегти в Obsidian (Inbox)"
NODE_LABELS = {
    "intake": "Перевірка запиту",
    "retrieve_context": "Пошук правил у базі знань",
    "pipeline_writer": "Автор пише workflow",
    "yaml_check": "Детермінована перевірка YAML",
    "security_reviewer": "Рецензент безпеки",
    "cost_reviewer": "Рецензент вартості",
    "reviews": "Збирання рецензій",
    "devops_lead": "DevOps lead ухвалює рішення",
    "gate": "Рішення",
    "publish": "Формування звіту",
    "reject": "Запит відхилено",
}
STOP_LABELS = {
    "approved": "схвалено",
    "max_drafts": "ліміт чернеток",
    "rejected": "відхилено",
}

HISTORY_COLUMNS = {
    "created": "Час запуску",
    "kind": "Тип",
    "input": "Запит",
    "rating": "Оцінка",
    "stop_reason": "Результат",
    "llm_calls": "Викликів LLM",
    "seconds": "Секунд",
    "tokens": "Токенів",
}

TITLE = "Робоче місце DevOps-інженера"
STAGE_CAPTION = "Етап ЖЦ ПЗ: 6 Розгортання · артефакт: .github/workflows/ci.yml"
GUIDE = (
    "**Як користуватися**\n"
    "1. Уточніть правила команди у вкладці «Питання до бази знань».\n"
    "2. Опишіть workflow у вкладці «Команда агентів» і запустіть команду.\n"
    "3. Перевірте YAML, завантажте файл і збережіть погоджений результат."
)
TABS = ["Питання до бази знань", "Команда агентів", "Історія і метрики"]
ASK_CAPTION = "Відповіді лише з нотаток команди; кожне твердження має посилання на джерело."
REQUEST_HINT = (
    "CI для Python-бібліотеки: pytest на Python 3.11 і 3.12 для кожного push і pull request у main."
)
CHECK_OK = (
    "YAML пройшов перевірку: розбирається, є ключі on і jobs, дії зафіксовано за "
    "версією, права GITHUB_TOKEN дійсні."
)
CHECK_CAPTION = (
    "Перевірка не запускає workflow. Перегляньте самі: чи збігаються тригери, гілки і "
    "шляхи із запитом, чи існують названі файли, секрети і змінні."
)


def explain(exc: Exception) -> str:
    text = str(exc)
    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        if "PerMinute" in text:
            return "Забагато запитів за хвилину. Зачекайте хвилину і повторіть запуск."
        return "Вичерпано денну квоту Gemini API. Спробуйте пізніше: ліміт оновлюється щодоби."
    return f"Помилка під час запуску: {type(exc).__name__}: {text[:300]}"


def yes(value: bool) -> str:
    return "так" if value else "ні"


def demote_headings(markdown: str, levels: int = 2) -> str:
    """Заголовки звіту на два рівні нижче, щоб він не перекривав заголовки сторінки.

    Рядки всередині блоків коду не змінюються: коментар YAML теж починається з #.
    """
    lines, fenced = [], False
    for line in markdown.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            line = "#" * levels + line
        lines.append(line)
    return "\n".join(lines)


def answer_markdown(answer: Answer) -> str:
    """Відповідь бази знань зі списком знайдених фрагментів і сумнівними посиланнями."""
    content = answer.linked_text
    if answer.sources:
        links = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
        content += f"\n\n**Фрагменти, знайдені агентом:**\n{links}"
    if answer.invalid_citations:
        content += "\n\n⚠️ Посилання без підтвердження: " + ", ".join(answer.invalid_citations)
    return content


def facts_line(facts: dict) -> str:
    """Факти про workflow одним рядком під перевіркою YAML."""
    return (
        f"jobs: {facts['jobs']} · дій зафіксовано: {facts['pinned_actions']} з "
        f"{facts['actions']} · явні permissions: {yes(facts['explicit_permissions'])} · "
        f"timeout-minutes у всіх jobs: {yes(facts['all_jobs_timeout'])} · "
        f"concurrency: {yes(facts['concurrency'])} · кеш: {yes(facts['cache'])}"
    )


def history_view(frame: pd.DataFrame) -> pd.DataFrame:
    """Журнал із назвами стовпців і значеннями українською."""
    view = frame[list(HISTORY_COLUMNS)].rename(columns=HISTORY_COLUMNS)
    view["Тип"] = view["Тип"].map({"ask": "питання", "team": "команда"})
    view["Час запуску"] = view["Час запуску"].str.replace("T", " ")
    view["Результат"] = view["Результат"].map(lambda v: STOP_LABELS.get(v, v) or "—")
    view["Оцінка"] = view["Оцінка"].map({1: "👍", 0: "👎"}).fillna("—")
    return view

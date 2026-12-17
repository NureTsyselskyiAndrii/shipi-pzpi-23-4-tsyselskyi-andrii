"""Робоче місце DevOps-інженера: база знань + команда агентів для workflow GitHub Actions.

Запуск: uv run streamlit run streamlit_app.py
Інтерфейс викликає лише методи сервісу (workbench/service.py).
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from workbench.service import TeamRun, WorkbenchService, build_service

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

st.set_page_config(page_title="Робоче місце DevOps-інженера", page_icon="🚀", layout="wide")


@st.cache_resource
def cached_service() -> WorkbenchService:
    return build_service()


def get_service() -> WorkbenchService | None:
    if "service" in st.session_state:  # тести і демонстраційний режим підставляють свій
        return st.session_state["service"]
    try:
        return cached_service()
    except Exception as exc:  # немає ключа, індексу чи сховища
        st.error(f"Не вдалося запустити сервіс: {exc}")
        st.info(
            "Перевірте .env (GEMINI_API_KEY, OBSIDIAN_VAULT, CHROMA_PATH) і побудуйте "
            "індекс бази знань: uv run python -m kb.indexer"
        )
        return None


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


service = get_service()
if service is None:
    st.stop()

state = st.session_state
state.setdefault("messages", [])
state.setdefault("team_runs", 0)
state.setdefault("questions", 0)
state.setdefault("saved", {})

tab_ask, tab_team, tab_history = st.tabs(
    ["Питання до бази знань", "Команда агентів", "Історія і метрики"]
)

# ---------------------------------------------------------------- UC1: база знань
with tab_ask:
    st.caption("Відповіді лише з нотаток команди; кожне твердження має посилання на джерело.")
    for message in state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            for source in message.get("sources", []):
                with st.expander(f"Фрагмент {source['label']}"):
                    st.markdown(source["text"] or "_повний текст нотатки_")
            if message.get("run_id"):
                rating = st.feedback("thumbs", key=f"rate_ask_{message['run_id']}")
                if rating is not None:
                    service.rate(message["run_id"], positive=bool(rating))
    question = st.chat_input(
        "Запитайте про правила команди: Terraform, мережа й безпека, вартість",
        disabled=state.questions >= MAX_QUESTIONS,
    )
    if question:
        state.questions += 1
        state.messages.append({"role": "user", "content": question})
        with st.status("Агент шукає в базі знань…", expanded=False) as status:

            def log(event: dict) -> None:
                if event["author"] != "user" and event["text"]:
                    status.write(f"{event['author']}: {event['text'][:80]}")

            try:
                answer = service.ask(question, on_event=log)
                status.update(label="Відповідь готова", state="complete")
            except Exception as exc:
                answer = None
                state.messages.append({"role": "assistant", "content": f":warning: {explain(exc)}"})
        if answer is not None:
            links = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
            content = answer.linked_text + (
                f"\n\n**Фрагменти, знайдені агентом:**\n{links}" if links else ""
            )
            if answer.invalid_citations:
                content += "\n\n:warning: Посилання без підтвердження: " + ", ".join(
                    answer.invalid_citations
                )
            state.messages.append(
                {
                    "role": "assistant",
                    "content": content,
                    "run_id": answer.run_id,
                    "sources": answer.sources,
                }
            )
        st.rerun()


# ---------------------------------------------------------------- UC2-UC4: команда агентів
def show_run(run: TeamRun) -> None:
    cols = st.columns(5)
    cols[0].metric("Чернеток", run.result.state.get("drafts", "—"))
    cols[1].metric("Викликів LLM", sum(run.result.llm_calls.values()))
    cols[2].metric("Токенів", run.result.tokens)
    cols[3].metric("Час, с", run.result.seconds)
    cols[4].metric("Результат", STOP_LABELS.get(run.stop_reason, run.stop_reason or "—"))
    if run.rejected:
        st.warning(run.result.final_text or "Запит відхилено.")
        return

    if run.kb_sources:
        links = ", ".join(f"[{s['label']}]({s['url']})" for s in run.kb_sources)
        st.caption(f"Правила з бази знань, передані автору workflow: {links}")
    else:
        st.caption("У базі знань не знайдено правил, релевантних запиту.")
    with st.expander("Звіт команди", expanded=True):
        st.markdown(demote_headings(run.linked_report))

    st.subheader("Перевірка YAML перед завантаженням")
    yaml_text = st.text_area(
        "Workflow (можна відредагувати; перевірка виконується після кожної зміни)",
        value=run.workflow,
        height=360,
        key=f"yaml_{run.run_id}",
    )
    check = service.check_yaml(yaml_text)
    facts = check.facts
    if check.ok:
        st.success(
            "YAML пройшов перевірку: розбирається, є ключі on і jobs, дії зафіксовано за "
            "версією, права GITHUB_TOKEN дійсні."
        )
        st.caption(
            "Перевірка не запускає workflow. Перегляньте самі: чи збігаються тригери, гілки і "
            "шляхи із запитом, чи існують названі файли, секрети і змінні."
        )
    else:
        st.error(
            "YAML не пройшов перевірку, завантаження і збереження заблоковано:\n"
            + "\n".join(f"- {issue}" for issue in check.issues)
        )
    st.caption(
        f"jobs: {facts['jobs']} · дій зафіксовано: {facts['pinned_actions']} з "
        f"{facts['actions']} · явні permissions: {yes(facts['explicit_permissions'])} · "
        f"timeout-minutes у всіх jobs: {yes(facts['all_jobs_timeout'])} · "
        f"concurrency: {yes(facts['concurrency'])} · кеш: {yes(facts['cache'])}"
    )
    artifact = service.export_workflow(run, yaml_text) if check.ok else None
    stem = Path(run.file_name).stem
    c1, c2, c3 = st.columns(3)
    c1.download_button(
        f"Завантажити {run.file_name}",
        data=artifact.yaml if artifact else "",
        file_name=run.file_name,
        mime="application/x-yaml",
        disabled=artifact is None,
        on_click="ignore",
    )
    c2.download_button(
        "Завантажити ZIP для репозиторію",
        data=artifact.zip_bytes if artifact else b"",
        file_name=f"{stem}-workflow.zip",
        mime="application/zip",
        disabled=artifact is None,
        on_click="ignore",
        help="Розпакуйте в корінь репозиторію: архів уже містить шлях .github/workflows/",
    )
    c3.download_button(
        "Завантажити звіт .md",
        data=run.report,
        file_name=f"{stem}-report.md",
        mime="text/markdown",
        on_click="ignore",
    )
    if artifact:
        st.caption(f"Місце файла в репозиторії: `{artifact.path}`")

    st.subheader("Перевірка людиною")
    saved_name = state.saved.get(run.run_id)
    reviewer = st.text_input("Ваше ім'я", key=f"reviewer_{run.run_id}")
    confirmed = st.checkbox(
        "Я перевірив workflow, зауваження безпеки і вартості", key=f"confirm_{run.run_id}"
    )
    can_save = confirmed and bool(reviewer.strip()) and check.ok and not saved_name
    if st.button(SAVE_LABEL, disabled=not can_save, key=f"save_{run.run_id}"):
        path = service.save_workflow(run, reviewer, yaml_text, confirmed=confirmed)
        state.saved[run.run_id] = path.name
        st.rerun()  # перемалювати: кнопка стає неактивною, повторного запису не буде
    if saved_name:
        st.success(
            f"Збережено: Inbox/{saved_name}. Переіндексуйте базу знань: uv run python -m kb.indexer"
        )
    elif not can_save:
        st.caption("Щоб зберегти, введіть ім'я, поставте позначку і виправте YAML, якщо треба.")
    st.caption("Оцініть результат:")
    rating = st.feedback("thumbs", key=f"rate_{run.run_id}")
    if rating is not None:
        service.rate(run.run_id, positive=bool(rating))


with tab_team:
    limit_reached = state.team_runs >= MAX_TEAM_RUNS
    with st.form("team_form"):
        request = st.text_area(
            "Опис workflow",
            height=120,
            placeholder="CI для Python-бібліотеки: pytest на Python 3.11 і 3.12 "
            "для кожного push і pull request у main.",
        )
        submitted = st.form_submit_button("Запустити команду", disabled=limit_reached)
    if limit_reached:
        st.info(f"Ліміт {MAX_TEAM_RUNS} запусків команди на сесію вичерпано: це захищає квоту.")
    if submitted and not request.strip():
        st.warning("Опишіть, що має робити workflow.")
    elif submitted:
        state.team_runs += 1
        with st.status("Команда працює…", expanded=True) as status:

            def show(event: dict) -> None:
                base = event["node"].split("@")[0]
                if base in NODE_LABELS:
                    route = f" → {event['route']}" if event["route"] else ""
                    status.write(f"{NODE_LABELS[base]}{route}")

            try:
                state.last_run = service.run_team(request.strip(), on_event=show)
                status.update(label="Готово", state="complete", expanded=False)
            except Exception as exc:
                status.update(label="Помилка", state="error")
                st.error(explain(exc))
    run = state.get("last_run")
    if run:
        show_run(run)

# ---------------------------------------------------------------- UC5: історія і метрики
with tab_history:
    summary = service.history.summary()
    cols = st.columns(5)
    cols[0].metric("Запусків", summary["runs"] or 0)
    cols[1].metric("Сер. викликів LLM", round(summary["avg_calls"] or 0, 1))
    cols[2].metric("Сер. час, с", round(summary["avg_seconds"] or 0, 1))
    share = summary["positive_share"]
    cols[3].metric("Позитивних оцінок", "—" if share is None else f"{share:.0%}")
    cols[4].metric("Збережено в базу знань", summary["saved"] or 0)
    rows = service.history.list()
    if rows:
        frame = pd.DataFrame(rows)
        view = frame[list(HISTORY_COLUMNS)].rename(columns=HISTORY_COLUMNS)
        view["Тип"] = view["Тип"].map({"ask": "питання", "team": "команда"})
        view["Час запуску"] = view["Час запуску"].str.replace("T", " ")
        view["Результат"] = view["Результат"].map(lambda v: STOP_LABELS.get(v, v) or "—")
        view["Оцінка"] = view["Оцінка"].map({1: "👍", 0: "👎"}).fillna("—")
        st.dataframe(view, hide_index=True)
        st.download_button(
            "Експорт CSV",
            frame.to_csv(index=False),
            file_name="runs.csv",
            mime="text/csv",
            on_click="ignore",
        )
    else:
        st.caption("Запусків ще немає.")

# Бічну панель малюємо останньою, щоб лічильник уже враховував поточний запуск
with st.sidebar:
    st.header("Робоче місце DevOps-інженера")
    st.caption("Етап ЖЦ ПЗ: 6 Розгортання · артефакт: .github/workflows/ci.yml")
    st.metric("Запусків команди в сесії", f"{state.team_runs} / {MAX_TEAM_RUNS}")
    st.caption(f"Сховище Obsidian: {service.vault_name or 'не налаштовано'}")
    st.markdown(
        "**Як користуватися**\n"
        "1. Уточніть правила команди у вкладці «Питання до бази знань».\n"
        "2. Опишіть workflow у вкладці «Команда агентів» і запустіть команду.\n"
        "3. Перевірте YAML, завантажте файл і збережіть погоджений результат."
    )

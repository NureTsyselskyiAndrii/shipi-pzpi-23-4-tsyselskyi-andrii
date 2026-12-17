"""Той самий сервіс з інтерфейсом Gradio: порівняння зі Streamlit (просунутий крок 17).

Запуск: uv run --group gradio python gradio_app.py     # http://localhost:7860
Інтерфейс викликає лише методи сервісу (workbench/service.py).
"""

import queue
import tempfile
import threading
from collections.abc import Callable, Iterator
from pathlib import Path

import gradio as gr
import pandas as pd

from workbench.service import TeamRun, WorkbenchService, build_service
from workbench.ui_text import (
    ASK_CAPTION,
    CHECK_CAPTION,
    CHECK_OK,
    GUIDE,
    MAX_QUESTIONS,
    MAX_TEAM_RUNS,
    NODE_LABELS,
    REQUEST_HINT,
    SAVE_LABEL,
    STAGE_CAPTION,
    STOP_LABELS,
    TABS,
    TITLE,
    answer_markdown,
    demote_headings,
    explain,
    facts_line,
    history_view,
)

OFF = gr.update(interactive=False)
WIDTHS = ["14%", "10%", "32%", "9%", "11%", "8%", "8%", "8%"]  # стовпці журналу


def stream(call: Callable, text: str) -> Iterator[tuple[str, object]]:
    """Події сервісу як генератор: сервіс синхронний, тому працює в окремому потоці."""
    events: queue.Queue = queue.Queue()

    def work() -> None:
        try:
            events.put(("done", call(text, on_event=lambda e: events.put(("event", e)))))
        except Exception as exc:
            events.put(("error", exc))

    threading.Thread(target=work, daemon=True).start()
    while True:
        kind, value = events.get()
        yield kind, value
        if kind != "event":
            return


class Handlers:
    """Обробники подій: приймають значення компонентів, повертають їхні оновлення."""

    def __init__(self, service: WorkbenchService):
        self.service = service
        self.tmp = Path(tempfile.mkdtemp(prefix="workbench-gradio-"))

    # UC1 ------------------------------------------------------------------
    def ask(self, question: str, chat: list, asked: int, run_ids: dict):
        question = question.strip()
        if not question or asked >= MAX_QUESTIONS:
            return "", chat, asked, run_ids
        chat = [*chat, {"role": "user", "content": question}]
        try:
            answer = self.service.ask(question)
        except Exception as exc:
            chat.append({"role": "assistant", "content": f"⚠️ {explain(exc)}"})
            return "", chat, asked + 1, run_ids
        run_ids = {**run_ids, len(chat): answer.run_id}  # номер повідомлення -> запуск
        chat.append({"role": "assistant", "content": answer_markdown(answer)})
        for source in answer.sources:
            chat.append(
                {
                    "role": "assistant",
                    "content": source["text"] or "повний текст нотатки",
                    "metadata": {"title": f"Фрагмент {source['label']}", "status": "done"},
                }
            )
        return "", chat, asked + 1, run_ids

    def rate_answer(self, run_ids: dict, event: gr.LikeData) -> None:
        if event.index in run_ids and isinstance(event.liked, bool):
            self.service.rate(run_ids[event.index], positive=event.liked)

    # UC2 ------------------------------------------------------------------
    def run_team(self, request: str, runs: int):
        """Генератор: журнал роботи агентів, лічильник, кнопка, запуск і його поля."""
        keep = (gr.skip(),) * 6
        request = request.strip()
        if not request:
            yield "⚠️ Опишіть, що має робити workflow.", runs, gr.skip(), *keep
            return
        if runs >= MAX_TEAM_RUNS:
            yield f"Ліміт {MAX_TEAM_RUNS} запусків команди на сесію вичерпано.", runs, OFF, *keep
            return
        runs += 1
        log = ["**Команда працює…**"]
        yield log[0], runs, OFF, *keep
        for kind, value in stream(self.service.run_team, request):
            if kind == "event":
                base = value["node"].split("@")[0]
                if base in NODE_LABELS:
                    route = f" → {value['route']}" if value["route"] else ""
                    log.append(f"- {NODE_LABELS[base]}{route}")
                    yield "\n".join(log), runs, OFF, *keep
                continue
            button = gr.update(interactive=runs < MAX_TEAM_RUNS)
            if kind == "error":
                yield f"⚠️ {explain(value)}", runs, button, *keep
                return
            log[0] = "**Готово**"
            yield "\n".join(log), runs, button, *self.show(value)

    def show(self, run: TeamRun):
        result = run.result
        summary = (
            "| Чернеток | Викликів LLM | Токенів | Час, с | Результат |\n|---|---|---|---|---|\n"
            f"| {result.state.get('drafts', '—')} | {sum(result.llm_calls.values())} "
            f"| {result.tokens} | {result.seconds} "
            f"| {STOP_LABELS.get(run.stop_reason, run.stop_reason or '—')} |"
        )
        if run.rejected:
            text = result.final_text or "Запит відхилено."
            return run, f"{summary}\n\n⚠️ {text}", "", "", gr.update(visible=False), gr.skip()
        links = ", ".join(f"[{s['label']}]({s['url']})" for s in run.kb_sources)
        rules = (
            f"Правила з бази знань, передані автору workflow: {links}"
            if links
            else "У базі знань не знайдено правил, релевантних запиту."
        )
        report = demote_headings(run.linked_report)
        report_path = self.write(run, f"{Path(run.file_name).stem}-report.md", run.report.encode())
        return (
            run,
            f"{summary}\n\n{rules}",
            report,
            run.workflow,
            gr.update(visible=True),
            gr.update(value=report_path),
        )

    def write(self, run: TeamRun, name: str, data: bytes) -> str:
        path = self.tmp / run.run_id / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        return str(path)

    # UC3 ------------------------------------------------------------------
    def check(self, run: TeamRun | None, yaml_text: str, reviewer: str, ok: bool, saved: dict):
        """Перевірка YAML після кожної зміни: повідомлення, дві кнопки файлів, збереження."""
        if run is None or run.rejected:
            return "", OFF, OFF, OFF
        result = self.service.check_yaml(yaml_text)
        facts = facts_line(result.facts)
        if not result.ok:
            issues = "\n".join(f"- {issue}" for issue in result.issues)
            text = "❌ YAML не пройшов перевірку, завантаження і збереження заблоковано:"
            return f"{text}\n{issues}\n\n{facts}", OFF, OFF, OFF
        artifact = self.service.export_workflow(run, yaml_text)
        stem = Path(run.file_name).stem
        return (
            f"✅ {CHECK_OK}\n\n{CHECK_CAPTION}\n\n{facts}\n\nМісце файла: `{artifact.path}`",
            gr.update(
                label=f"Завантажити {run.file_name}",
                value=self.write(run, run.file_name, artifact.yaml.encode()),
                interactive=True,
            ),
            gr.update(
                value=self.write(run, f"{stem}-workflow.zip", artifact.zip_bytes),
                interactive=True,
            ),
            gr.update(interactive=ok and bool(reviewer.strip()) and run.run_id not in saved),
        )

    # UC4 ------------------------------------------------------------------
    def save(self, run: TeamRun | None, yaml_text: str, reviewer: str, ok: bool, saved: dict):
        if run is None or run.run_id in saved:
            return gr.skip(), saved, OFF
        try:
            path = self.service.save_workflow(run, reviewer, yaml_text, confirmed=ok)
        except (PermissionError, ValueError, RuntimeError) as exc:
            return f"⚠️ Не збережено: {exc}", saved, gr.skip()
        text = (
            f"✅ Збережено: Inbox/{path.name}. "
            "Переіндексуйте базу знань: uv run python -m kb.indexer"
        )
        return text, {**saved, run.run_id: path.name}, OFF

    # UC5 ------------------------------------------------------------------
    def rate_run(self, run: TeamRun | None, choice: str | None) -> None:
        if run and choice:
            self.service.rate(run.run_id, positive=choice == "👍")

    def history(self):
        summary = self.service.history.summary()
        share = summary["positive_share"]
        text = (
            "| Запусків | Сер. викликів LLM | Сер. час, с | Позитивних оцінок | Збережено |\n"
            f"|---|---|---|---|---|\n| {summary['runs'] or 0} "
            f"| {round(summary['avg_calls'] or 0, 1)} | {round(summary['avg_seconds'] or 0, 1)} "
            f"| {'—' if share is None else f'{share:.0%}'} | {summary['saved'] or 0} |"
        )
        rows = self.service.history.list()
        if not rows:
            return text, None, OFF
        frame = pd.DataFrame(rows)
        path = self.tmp / "runs.csv"
        frame.to_csv(path, index=False)
        return text, history_view(frame), gr.update(value=str(path), interactive=True)


def build_app(service: WorkbenchService) -> gr.Blocks:
    h = Handlers(service)
    with gr.Blocks(title=TITLE, analytics_enabled=False) as demo:
        run, saved, run_ids = gr.State(None), gr.State({}), gr.State({})
        asked, runs = gr.State(0), gr.State(0)
        with gr.Sidebar():
            gr.Markdown(f"## {TITLE}\n{STAGE_CAPTION}")
            counter = gr.Markdown(f"Запусків команди в сесії: **0 / {MAX_TEAM_RUNS}**")
            gr.Markdown(f"Сховище Obsidian: {service.vault_name or 'не налаштовано'}\n\n{GUIDE}")

        with gr.Tab(TABS[0]):
            gr.Markdown(ASK_CAPTION)
            chat = gr.Chatbot(label="Діалог", height=460, buttons=["copy"])
            question = gr.Textbox(label="Питання", placeholder="Запитайте про правила команди")
            ask_state = [question, chat, asked, run_ids]
            question.submit(h.ask, ask_state, ask_state, api_name="ask")
            chat.like(h.rate_answer, run_ids, None, api_visibility="private")

        with gr.Tab(TABS[1]):
            request = gr.Textbox(label="Опис workflow", lines=4, placeholder=REQUEST_HINT)
            start = gr.Button("Запустити команду", variant="primary")
            log = gr.Markdown()
            summary = gr.Markdown()
            with gr.Column(visible=False) as result:
                with gr.Accordion("Звіт команди"):
                    report = gr.Markdown()
                gr.Markdown("### Перевірка YAML перед завантаженням")
                # без вбудованої кнопки завантаження: вона віддала б файл в обхід перевірки
                editor = gr.Code(
                    label="Workflow", language="yaml", interactive=True, buttons=["copy"]
                )
                message = gr.Markdown()
                with gr.Row():
                    get_yaml = gr.DownloadButton("Завантажити workflow", interactive=False)
                    get_zip = gr.DownloadButton(
                        "Завантажити ZIP для репозиторію", interactive=False
                    )
                    get_report = gr.DownloadButton("Завантажити звіт .md")
                gr.Markdown("### Перевірка людиною")
                reviewer = gr.Textbox(label="Ваше ім'я")
                confirmed = gr.Checkbox(label="Я перевірив workflow, зауваження безпеки і вартості")
                save = gr.Button(SAVE_LABEL, interactive=False)
                saved_text = gr.Markdown()
                rating = gr.Radio(["👍", "👎"], label="Оцініть результат")

            fields = [run, summary, report, editor, result, get_report]
            start.click(
                lambda: (False, None, ""),
                None,
                [confirmed, rating, saved_text],
                api_visibility="private",
            ).then(h.run_team, [request, runs], [log, runs, start, *fields], api_name="run_team")
            runs.change(
                lambda n: f"Запусків команди в сесії: **{n} / {MAX_TEAM_RUNS}**",
                runs,
                counter,
                api_visibility="private",
            )
            review = [run, editor, reviewer, confirmed, saved]
            gr.on(
                [run.change, editor.change, reviewer.change, confirmed.change, saved.change],
                h.check,
                review,
                [message, get_yaml, get_zip, save],
                api_name="check",
            )
            save.click(h.save, review, [saved_text, saved, save], api_name="save")
            rating.input(h.rate_run, [run, rating], None, api_visibility="private")

        with gr.Tab(TABS[2]) as history_tab:
            totals = gr.Markdown()
            table = gr.Dataframe(interactive=False, wrap=True, column_widths=WIDTHS)
            export = gr.DownloadButton("Експорт CSV", interactive=False)
            history_tab.select(h.history, None, [totals, table, export], api_name="history")
    return demo


def launch(service: WorkbenchService, port: int = 7860, **options):
    """Лише localhost: без публічного посилання share і без збирання статистики."""
    return build_app(service).launch(
        server_name="127.0.0.1", server_port=port, share=False, footer_links=[], **options
    )


if __name__ == "__main__":
    launch(build_service())

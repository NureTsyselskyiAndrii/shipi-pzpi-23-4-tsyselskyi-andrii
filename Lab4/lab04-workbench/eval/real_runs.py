"""Справжні запуски сервісу для журналу: питання і завдання з real_requests.json.

uv run python -m eval.real_runs            # виконує ще не виконані запити
Результати: журнал SQLite (WORKBENCH_DB) і eval/runs/<id>.json для перевірки людиною.
"""

import json
import time
from pathlib import Path

from workbench.service import build_service

HERE = Path(__file__).parent
OUT = HERE / "runs"
CALL_S = 5  # безкоштовний рівень: 15 запитів до моделі на хвилину, беремо 12


def with_retry(action, text: str):
    """Хвилинний ліміт 429: чекаємо хвилину і повторюємо; невдала спроба в журнал не йде."""
    for attempt in range(3):
        try:
            return action(text)
        except Exception as exc:
            if "PerMinute" not in str(exc) or attempt == 2:
                raise
            print("429 per minute, waiting 60 s", flush=True)
            time.sleep(60)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    service = build_service()
    for item in json.loads((HERE / "real_requests.json").read_text(encoding="utf-8")):
        path = OUT / f"{item['id']}.json"
        if path.exists():
            continue
        if item["kind"] == "ask":
            run = with_retry(service.ask, item["text"])
            data = {
                "answer": run.text,
                "sources": [s["label"] for s in run.sources],
                "invalid_citations": run.invalid_citations,
            }
        else:
            run = with_retry(service.run_team, item["text"])
            data = {
                "stop_reason": run.stop_reason,
                "drafts": run.result.state.get("drafts"),
                "kb_sources": [s["label"] for s in run.kb_sources],
                "file_name": run.file_name,
                "workflow": run.workflow,
                "report": run.report,
            }
        result = run.result
        data = {
            **item,
            "run_id": run.run_id,
            "llm_calls": result.llm_calls,
            "tokens": result.tokens,
            "seconds": result.seconds,
            **data,
            "trace": result.trace,
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(item["id"], sum(result.llm_calls.values()), result.tokens, result.seconds, flush=True)
        time.sleep(CALL_S * (1 + sum(result.llm_calls.values())))


if __name__ == "__main__":
    main()

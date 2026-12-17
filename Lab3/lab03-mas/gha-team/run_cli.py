"""Запуск системи з термінала зі збереженням звіту, workflow і трасування.

uv run python run_cli.py "опис workflow" [--mode team|solo|coordinator]
"""

import argparse
import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path

from google.adk import Workflow
from google.adk.runners import InMemoryRunner
from google.genai import types

APP_NAME = "gha_team"


async def run_once(agent, request: str) -> dict:
    """Виконує агента або граф один раз і повертає стан, трасування і метрики."""
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(
        app_name=APP_NAME, user_id="student"
    )
    trace, calls, tokens = [], defaultdict(int), defaultdict(int)
    final_text = ""  # повний текст останньої відповіді (у trace - лише 300 символів)
    started = time.perf_counter()
    message = types.Content(role="user", parts=[types.Part(text=request)])
    async for event in runner.run_async(
        user_id="student", session_id=session.id, new_message=message
    ):
        text = ""
        if event.content and event.content.parts:
            text = "".join(p.text or "" for p in event.content.parts)
        route = event.actions.route if event.actions else None
        # Події вузлів-функцій мають автором сам граф; їх не рахуємо як виклики LLM
        from_model = (
            text
            and event.author != "user"
            and not (isinstance(agent, Workflow) and event.author == agent.name)
        )
        if text and event.author != "user":
            final_text = text
        if event.usage_metadata or from_model:
            calls[event.author] += 1
        if event.usage_metadata:
            tokens[event.author] += event.usage_metadata.total_token_count or 0
        node = (event.node_info.path or "") if event.node_info else ""
        trace.append(
            {
                "t": round(time.perf_counter() - started, 2),
                "author": event.author,
                "node": node.split("/")[-1],
                "route": route,
                "text": text[:300],
            }
        )
    session = await runner.session_service.get_session(
        app_name=APP_NAME, user_id="student", session_id=session.id
    )
    return {
        "state": dict(session.state) if session else {},
        "trace": trace,
        "llm_calls": dict(calls),
        "tokens": dict(tokens),
        "seconds": round(time.perf_counter() - started, 2),
        "final_text": final_text,
    }


def is_rejected(result: dict) -> bool:
    """Вузол intake відхилив запит: звіту немає, є лише пояснення."""
    return any(step["node"].startswith("reject@") for step in result["trace"])


def main() -> None:
    from google.adk.models import Gemini

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent, flatten_solo
    from app.coordinator import build_coordinator
    from app.nodes import clean_yaml, render_report

    parser = argparse.ArgumentParser()
    parser.add_argument("request")
    parser.add_argument(
        "--mode", choices=["team", "solo", "coordinator"], default="team"
    )
    args = parser.parse_args()

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
    agent = {
        "team": build_workflow,
        "solo": build_solo_agent,
        "coordinator": build_coordinator,
    }[args.mode](model)
    result = asyncio.run(run_once(agent, args.request))
    if is_rejected(result):
        print(result["final_text"])
        return
    result["model"] = MODEL
    out = Path("runs") / time.strftime("%Y%m%d_%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    if args.mode == "coordinator":
        for step in result["trace"]:
            print(f"{step['t']:>6}s  {step['author']:<20} {step['text'][:90]!r}")
        print(f"\nLLM calls: {result['llm_calls']}, time: {result['seconds']} s")
    else:
        state = result["state"]
        if args.mode == "solo":
            state = flatten_solo(state, args.request)
        report = state.get("report") or render_report(state)
        print(report)
        print(
            f"\n[{args.mode}] LLM calls: {result['llm_calls']}, "
            f"tokens: {sum(result['tokens'].values())}, time: {result['seconds']} s"
        )
        (out / f"{args.mode}_report.md").write_text(report, encoding="utf-8")
        draft = state.get("draft") or {}
        if draft.get("workflow_yaml"):
            (
                out / f"{args.mode}_{Path(draft.get('file_name') or 'ci.yml').name}"
            ).write_text(clean_yaml(draft["workflow_yaml"]), encoding="utf-8")
    (out / f"{args.mode}_trace.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    print(f"saved: {out}")


if __name__ == "__main__":
    main()

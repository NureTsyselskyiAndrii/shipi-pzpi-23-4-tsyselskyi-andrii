"""Запуск ADK-агента з термінала із записом трасування (експеримент ЛР 1).

    uv run python run_trace.py "Порівняй три ризики з найвищими номерами в рейтингу" --tag E3-adk-r1

Трасування traces/adk_*.json має ті самі поля, що й у manual-agent: кількість звернень до
моделі (події моделі), виклики інструментів з аргументами і результатами, час, відповідь.
"""

import argparse
import json
import re
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

from app.agent import MODEL, root_agent  # noqa: E402

TRACES = Path("traces")


def trace_path(tag: str | None) -> Path:
    TRACES.mkdir(exist_ok=True)
    name = f"adk_{time.strftime('%Y%m%d_%H%M%S')}"
    if tag:
        name += "_" + re.sub(r"[^A-Za-z0-9_.-]", "-", tag)
    return TRACES / f"{name}.json"


def run(goal: str) -> dict:
    runner = InMemoryRunner(agent=root_agent, app_name="app")
    session = runner.session_service.create_session_sync(
        app_name="app", user_id="student"
    )
    message = types.Content(role="user", parts=[types.Part.from_text(text=goal)])
    trace, answer_parts, error = [], [], None
    llm_calls = actions = 0
    tokens = {"prompt": 0, "output": 0}
    started = time.perf_counter()
    try:
        for event in runner.run(
            user_id="student", session_id=session.id, new_message=message
        ):
            at = round(time.perf_counter() - started, 2)
            content = event.content
            if content is None or event.partial:
                continue
            if content.role == "model":
                llm_calls += 1
                usage = event.usage_metadata
                if usage:
                    tokens["prompt"] += usage.prompt_token_count or 0
                    tokens["output"] += usage.candidates_token_count or 0
                calls = event.get_function_calls()
                for call in calls:
                    actions += 1
                    trace.append(
                        {
                            "t": at,
                            "type": "tool_call",
                            "name": call.name,
                            "args": dict(call.args or {}),
                        }
                    )
                text = "".join(
                    p.text for p in content.parts or [] if p.text and not p.thought
                )
                if text:
                    trace.append({"t": at, "type": "model_text", "text": text})
                    if not calls:
                        answer_parts.append(text)
            for response in event.get_function_responses():
                trace.append(
                    {
                        "t": at,
                        "type": "tool_result",
                        "name": response.name,
                        "result": str(
                            (response.response or {}).get("result", response.response)
                        ),
                    }
                )
    except Exception as exc:  # 429, 503, 404 тощо: фіксуємо в трасуванні
        error = f"{type(exc).__name__}: {exc}"[:500]
    return {
        "goal": goal,
        "model": MODEL,
        "system": "adk",
        "llm_calls": llm_calls,
        "actions": actions,
        "seconds": round(time.perf_counter() - started, 2),
        "tokens": tokens,
        "error": error,
        "final_answer": "\n".join(answer_parts),
        "trace": trace,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ADK-агент ЛР 1 з трасуванням")
    parser.add_argument("goal")
    parser.add_argument("--tag")
    args = parser.parse_args()
    result = run(args.goal)
    print("FINAL ANSWER:\n" + result["final_answer"])
    if result["error"]:
        print("ERROR: " + result["error"])
    print(
        f"\n[adk] LLM calls: {result['llm_calls']}, actions: {result['actions']}, "
        f"time: {result['seconds']:.2f} s"
    )
    path = trace_path(args.tag)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"trace saved: {path}")


if __name__ == "__main__":
    main()

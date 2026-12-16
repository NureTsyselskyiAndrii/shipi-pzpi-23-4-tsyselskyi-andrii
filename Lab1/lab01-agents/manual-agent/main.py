"""Інтерфейс командного рядка мінімального агента (ЛР 1, OWASP Top 10:2025)."""

import argparse
import json
import re
import time
from pathlib import Path

from agent.errors import FatalLLMError
from agent.loop import MAX_LLM_CALLS, MAX_STEPS, run_agent
from agent.reasoning import MODEL
from baseline import one_shot_answer

TRACES = Path("traces")


def _trace_path(prefix: str, tag: str | None) -> Path:
    TRACES.mkdir(exist_ok=True)
    name = f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}"
    if tag:
        name += "_" + re.sub(r"[^A-Za-z0-9_.-]", "-", tag)
    return TRACES / f"{name}.json"


def save_trace(state, seconds: float, tag: str | None = None) -> Path:
    path = _trace_path("trace", tag)
    payload = {
        "goal": state.goal,
        "model": MODEL,
        "stop_reason": state.stop_reason,
        "steps": state.step,
        "llm_calls": state.llm_calls,
        "actions": state.actions,
        "seconds": round(seconds, 2),
        "final_answer": state.final_answer,
        "trace": state.trace,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_oneshot(goal: str, answer: str | None, seconds: float, error: str | None,
                 tag: str | None = None) -> Path:
    path = _trace_path("oneshot", tag)
    payload = {"goal": goal, "model": MODEL, "mode": "oneshot", "llm_calls": 1,
               "seconds": round(seconds, 2), "usage": one_shot_answer.last_usage,
               "answer": answer, "error": error}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Мінімальний AI-агент (ЛР 1): OWASP Top 10:2025")
    parser.add_argument("goal", help="мета агента в лапках")
    parser.add_argument("--mode", choices=["agent", "oneshot"], default="agent")
    parser.add_argument("--max-steps", type=int, default=MAX_STEPS,
                        help=f"ліміт кроків циклу (типово {MAX_STEPS})")
    parser.add_argument("--max-llm-calls", type=int, default=MAX_LLM_CALLS,
                        help=f"ліміт звернень до моделі (типово {MAX_LLM_CALLS})")
    parser.add_argument("--tag", help="мітка у назві файла трасування, наприклад E1-agent-r1")
    args = parser.parse_args()

    started = time.perf_counter()
    if args.mode == "oneshot":
        answer, error = None, None
        try:
            answer = one_shot_answer(args.goal)
            print(answer)
        except FatalLLMError as exc:
            error = str(exc)
            print(f"ERROR: {error}")
        seconds = time.perf_counter() - started
        print(f"\n[one-shot] LLM calls: 1, time: {seconds:.2f} s")
        print(f"trace saved: {save_oneshot(args.goal, answer, seconds, error, args.tag)}")
        return

    state = run_agent(args.goal, max_steps=args.max_steps, max_llm_calls=args.max_llm_calls)
    seconds = time.perf_counter() - started
    print("\nFINAL ANSWER:\n" + (state.final_answer or ""))
    print(f"\n[agent] steps: {state.step}, LLM calls: {state.llm_calls}, actions: {state.actions}, "
          f"stop: {state.stop_reason}, time: {seconds:.2f} s")
    print(f"trace saved: {save_trace(state, seconds, args.tag)}")


if __name__ == "__main__":
    main()

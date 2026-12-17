"""Агент з базою знань Obsidian + Chroma (ЛР 2): режими agent, rag, oneshot."""

import argparse
import json
import re
import time
from pathlib import Path

from agent.errors import FatalLLMError
from agent.loop import MAX_LLM_CALLS, MAX_STEPS, run_agent
from agent.reasoning import MODEL
from baseline import one_shot_answer, rag_answer

TRACES = Path("traces")


def _trace_path(prefix: str, tag: str | None) -> Path:
    TRACES.mkdir(exist_ok=True)
    name = f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}"
    if tag:
        name += "_" + re.sub(r"[^A-Za-z0-9_.-]", "-", tag)
    return TRACES / f"{name}.json"


def _save(prefix: str, payload: dict, tag: str | None) -> Path:
    path = _trace_path(prefix, tag)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Агент з базою знань Obsidian + Chroma")
    parser.add_argument("goal", help="питання до бази знань у лапках")
    parser.add_argument("--mode", choices=["agent", "rag", "oneshot"], default="agent")
    parser.add_argument("--max-steps", type=int, default=MAX_STEPS)
    parser.add_argument("--max-llm-calls", type=int, default=MAX_LLM_CALLS)
    parser.add_argument("--tag", help="мітка у назві файла, наприклад B-agent-r1")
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
        seconds = round(time.perf_counter() - started, 2)
        print(f"\n[one-shot] LLM calls: 1, time: {seconds:.2f} s")
        path = _save("oneshot", {"goal": args.goal, "mode": "oneshot", "model": MODEL,
                                 "llm_calls": 1, "embedding_calls": 0, "seconds": seconds,
                                 "usage": one_shot_answer.last_usage,
                                 "final_answer": answer, "error": error, "trace": []},
                     args.tag)
        print(f"result saved: {path}")
        return

    from kb.tools import build_tools

    tools = build_tools()
    if args.mode == "rag":
        answer, fragments, error = None, None, None
        try:
            answer, fragments = rag_answer(args.goal, tools)
            print(answer)
        except FatalLLMError as exc:
            error = str(exc)
            print(f"ERROR: {error}")
        seconds = round(time.perf_counter() - started, 2)
        embed_calls = tools.store.embedder.calls
        print(f"\n[rag] LLM calls: 1, embedding calls: {embed_calls}, time: {seconds:.2f} s")
        path = _save("rag", {"goal": args.goal, "mode": "rag", "model": MODEL,
                             "llm_calls": 1, "embedding_calls": embed_calls,
                             "seconds": seconds, "usage": rag_answer.last_usage,
                             "final_answer": answer, "error": error,
                             "trace": [{"step": 1, "action": "search_knowledge",
                                        "arguments": {"query": args.goal},
                                        "observation": fragments}]},
                     args.tag)
        print(f"result saved: {path}")
        return

    state = run_agent(args.goal, tools, max_steps=args.max_steps,
                      max_llm_calls=args.max_llm_calls)
    seconds = round(time.perf_counter() - started, 2)
    embed_calls = tools.store.embedder.calls
    print("\nFINAL ANSWER:\n" + (state.final_answer or ""))
    print(f"\n[agent] steps: {state.step}, LLM calls: {state.llm_calls}, "
          f"actions: {state.actions}, embedding calls: {embed_calls}, "
          f"stop: {state.stop_reason}, time: {seconds:.2f} s")
    path = _save("trace", {"goal": state.goal, "mode": "agent", "model": MODEL,
                           "stop_reason": state.stop_reason, "steps": state.step,
                           "llm_calls": state.llm_calls, "actions": state.actions,
                           "embedding_calls": embed_calls, "seconds": seconds,
                           "final_answer": state.final_answer, "trace": state.trace},
                 args.tag)
    print(f"trace saved: {path}")


if __name__ == "__main__":
    main()

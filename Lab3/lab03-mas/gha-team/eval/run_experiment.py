"""Експеримент: команда агентів проти одного агента на тих самих запитах.

uv run python -m eval.run_experiment [--only R1,R2] [--systems team,solo] [--pause 20]
-> eval/results.csv (дописується), звіти eval/reports/<id>_<system>.md,
   трасування eval/traces/<id>_<system>.json.
Запуски, що вже є у results.csv, пропускаються: експеримент можна продовжити
наступного дня, коли відновиться квота безкоштовного рівня.
"""

import argparse
import asyncio
import csv
import json
from pathlib import Path

from app.baseline import flatten_solo
from app.nodes import render_report, workflow_facts, workflow_issues
from run_cli import run_once

HERE = Path(__file__).parent
RESULTS = HERE / "results.csv"


def metrics(state: dict, result: dict) -> dict:
    """Детерміновані ознаки якості результату + вартість."""
    draft = state.get("draft") or {}
    yaml_text = draft.get("workflow_yaml", "")
    facts = workflow_facts(yaml_text)
    sec = state.get("security_review") or {}
    cost = state.get("cost_review") or {}
    findings = sec.get("findings", [])
    return {
        "yaml_issues": len(workflow_issues(yaml_text)) if draft else None,
        "jobs": facts["jobs"],
        "actions": facts["actions"],
        "pinned_actions": facts["pinned_actions"],
        "explicit_permissions": facts["explicit_permissions"],
        "all_jobs_timeout": facts["all_jobs_timeout"],
        "concurrency": facts["concurrency"],
        "cache": facts["cache"],
        "security_findings": len(findings),
        "security_high": sum(f.get("severity") == "high" for f in findings),
        "cost_findings": len(cost.get("findings", [])),
        "est_minutes": cost.get("estimated_minutes_per_run"),
        "drafts": state.get("drafts", 1),
        "stop_reason": state.get("stop_reason", "single call"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


def done_runs() -> set[tuple[str, str]]:
    if not RESULTS.exists():
        return set()
    with open(RESULTS, encoding="utf-8") as f:
        return {(r["id"], r["system"]) for r in csv.DictReader(f)}


def append_row(row: dict) -> None:
    new = not RESULTS.exists()
    with open(RESULTS, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if new:
            writer.writeheader()
        writer.writerow(row)


async def experiment(
    agents: dict,
    requests: list[dict],
    pause: float = 2.0,
    save: bool = False,
    skip: set | None = None,
) -> list[dict]:
    rows = []
    for item in requests:
        for system, agent in agents.items():
            if skip and (item["id"], system) in skip:
                continue
            result = await run_once(agent, item["request"])
            state = result["state"]
            if system == "solo":
                state = flatten_solo(state, item["request"])
            row = {"id": item["id"], "system": system, **metrics(state, result)}
            rows.append(row)
            if save:
                (HERE / "reports").mkdir(exist_ok=True)
                (HERE / "traces").mkdir(exist_ok=True)
                report = state.get("report") or render_report(state)
                (HERE / "reports" / f"{item['id']}_{system}.md").write_text(
                    report, encoding="utf-8"
                )
                (HERE / "traces" / f"{item['id']}_{system}.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2, default=str),
                    encoding="utf-8",
                )
                append_row(row)
            print(row, flush=True)
            await asyncio.sleep(
                pause
            )  # пауза між запусками: ліміти безкоштовного рівня
    return rows


def main() -> None:
    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--only", help="ідентифікатори запитів через кому, наприклад R1,R2"
    )
    parser.add_argument("--systems", default="team,solo")
    parser.add_argument("--pause", type=float, default=20.0)
    args = parser.parse_args()

    # Безкоштовний рівень: 15 запитів на хвилину; після 429 чекаємо до хвилини
    retry = types.HttpRetryOptions(attempts=6, initial_delay=10, max_delay=60)
    model = Gemini(model=MODEL, retry_options=retry)
    builders = {"team": build_workflow, "solo": build_solo_agent}
    agents = {s: builders[s](model) for s in args.systems.split(",")}
    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        requests = [r for r in requests if r["id"] in wanted]
    print(f"model: {MODEL}")
    asyncio.run(experiment(agents, requests, args.pause, save=True, skip=done_runs()))


if __name__ == "__main__":
    main()

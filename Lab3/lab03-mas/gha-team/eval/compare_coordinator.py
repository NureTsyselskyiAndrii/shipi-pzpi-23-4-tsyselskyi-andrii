"""Просунутий крок 12: граф проти координатора на трьох запитах у трьох повторах.

uv run python -m eval.compare_coordinator [--pause 30]
-> eval/coordinator_results.csv (дописується), трасування eval/coordinator/<id>_<system>_r<k>.json,
   відповіді координатора eval/coordinator/<id>_coordinator_r<k>.md.
Перший повтор графа береться з основного експерименту (eval/traces/<id>_team.json),
щоб не витрачати квоту безкоштовного рівня; уже виконані запуски пропускаються.
"""

import argparse
import asyncio
import csv
import json
import re
from pathlib import Path

from app.nodes import clean_yaml, workflow_facts, workflow_issues
from run_cli import run_once

HERE = Path(__file__).parent
OUT_DIR = HERE / "coordinator"
RESULTS = HERE / "coordinator_results.csv"
REQUEST_IDS = ("R1", "R2", "R3")
REPEATS = 3
EXPERTS = {"pipeline_expert", "security_expert", "cost_expert"}
TEAM_AGENTS = {"pipeline_writer", "security_reviewer", "cost_reviewer", "devops_lead"}


def route(result: dict, members: set[str]) -> str:
    """Порядок, у якому агенти вперше з'явилися в трасуванні."""
    seen: list[str] = []
    for step in result["trace"]:
        if step["author"] in members and step["author"] not in seen:
            seen.append(step["author"])
    return " > ".join(seen) or "-"


def yaml_of(result: dict, system: str) -> str:
    if system == "team":
        return ((result.get("state") or {}).get("draft") or {}).get("workflow_yaml", "")
    match = re.search(r"```ya?ml\n(.*?)```", result.get("final_text", ""), re.S)
    return clean_yaml(match.group(1)) if match else ""


def row_for(item_id: str, system: str, repeat: int, result: dict) -> dict:
    text = yaml_of(result, system)
    facts = (
        workflow_facts(text) if text else {"jobs": 0, "pinned_actions": 0, "actions": 0}
    )
    members = TEAM_AGENTS if system == "team" else EXPERTS
    return {
        "id": item_id,
        "system": system,
        "repeat": repeat,
        "route": route(result, members),
        "agents": len(route(result, members).split(" > "))
        if route(result, members) != "-"
        else 0,
        "yaml_found": bool(text),
        "yaml_issues": len(workflow_issues(text)) if text else None,
        "jobs": facts["jobs"],
        "pinned_actions": f"{facts['pinned_actions']}/{facts['actions']}",
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


def done() -> set[tuple[str, str, int]]:
    if not RESULTS.exists():
        return set()
    with open(RESULTS, encoding="utf-8") as fh:
        return {(r["id"], r["system"], int(r["repeat"])) for r in csv.DictReader(fh)}


def append(row: dict) -> None:
    new = not RESULTS.exists()
    with open(RESULTS, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=row.keys())
        if new:
            writer.writeheader()
        writer.writerow(row)
    print(row, flush=True)


async def main_async(pause: float) -> None:
    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.coordinator import build_coordinator

    retry = types.HttpRetryOptions(attempts=6, initial_delay=10, max_delay=60)
    model = Gemini(model=MODEL, retry_options=retry)
    builders = {"team": build_workflow, "coordinator": build_coordinator}
    requests = {
        r["id"]: r["request"]
        for r in json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    }
    OUT_DIR.mkdir(exist_ok=True)
    skip = done()
    print(f"model: {MODEL}")
    for item_id in REQUEST_IDS:
        for repeat in range(1, REPEATS + 1):
            for system in ("team", "coordinator"):
                if (item_id, system, repeat) in skip:
                    continue
                if system == "team" and repeat == 1:
                    result = json.loads(
                        (HERE / "traces" / f"{item_id}_team.json").read_text(
                            encoding="utf-8"
                        )
                    )
                    append(row_for(item_id, system, repeat, result))
                    continue
                result = await run_once(builders[system](model), requests[item_id])
                stem = f"{item_id}_{system}_r{repeat}"
                (OUT_DIR / f"{stem}.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2, default=str),
                    encoding="utf-8",
                )
                append(row_for(item_id, system, repeat, result))
                await asyncio.sleep(pause)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pause", type=float, default=30.0)
    asyncio.run(main_async(parser.parse_args().pause))


if __name__ == "__main__":
    main()

"""Зведення результатів експерименту ЛР 1 (МВ, розділ 8) з файлів трасування.

Метрики llm_calls, дії, час і токени беруться з traces/*.json обох проєктів,
оцінки правильності, обґрунтованості й галюцинацій - з grades.csv (кожну відповідь
порівняно з фактами environment.py). Результат - experiment/results.md.

    python3 experiment/summarize.py
"""

import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "experiment" / "results.md"
TYPES = {"E1": "A", "E2": "B", "E3": "C", "E4": "D", "E5": "E"}
SYSTEMS = {"oneshot": "One-shot", "agent": "Власний агент", "adk": "ADK-агент"}


def norm_risk(value: str) -> str:
    """Короткий запис аргументу інструмента для порівняння траєкторій."""
    text = value.strip().lower()
    match = re.match(r"a?0?(\d{1,2})(?::2025)?$", text)
    return f"a{int(match.group(1)):02d}" if match else text


def load_runs() -> dict[str, dict]:
    runs: dict[str, dict] = {}
    for path in sorted((ROOT / "manual-agent" / "traces").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        tag = re.sub(r"^(trace|oneshot)_\d{8}_\d{6}_", "", path.stem)
        if data.get("mode") == "oneshot":
            usage = data.get("usage") or {}
            runs[tag] = dict(llm=data["llm_calls"], actions=0, seconds=data["seconds"],
                             path=[], stop=data.get("error") and "error" or "answer",
                             tokens=(usage.get("prompt_tokens") or 0) + (usage.get("output_tokens") or 0))
            continue
        tokens = sum((s.get("usage") or {}).get("prompt_tokens", 0) or 0
                     for s in data["trace"]) + sum(
            (s.get("usage") or {}).get("output_tokens", 0) or 0 for s in data["trace"])
        path_ = [f"{s['action']}({norm_risk(s['arguments']['risk'])})" if s["action"] in (
            "lookup_owasp_risk", "suggest_control") else s["action"] for s in data["trace"]]
        runs[tag] = dict(llm=data["llm_calls"], actions=data["actions"], seconds=data["seconds"],
                         path=path_, stop=data["stop_reason"], tokens=tokens)
    for path in sorted((ROOT / "adk-agent" / "traces").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        tag = re.sub(r"^adk_\d{8}_\d{6}_", "", path.stem)
        calls = [f"{t['name']}({norm_risk(t['args'].get('risk', ''))})"
                 for t in data["trace"] if t["type"] == "tool_call"]
        tok = data.get("tokens") or {}
        runs[tag] = dict(llm=data["llm_calls"], actions=data["actions"], seconds=data["seconds"],
                         path=calls + ["answer"], stop=data.get("error") and "error" or "answer",
                         tokens=(tok.get("prompt") or 0) + (tok.get("output") or 0))
    return runs


def load_grades() -> dict[str, dict]:
    with open(ROOT / "experiment" / "grades.csv", encoding="utf-8") as fh:
        return {row["tag"]: row for row in csv.DictReader(fh, delimiter=";")}


def final_tags(query: str, system: str, runs: dict) -> list[str]:
    """Прогони остаточної версії: для E2 - після виправлення (fix), для E4 - після
    правила «названий ризик перевіряти інструментом» (final)."""
    if system == "oneshot":
        tags = [f"{query}-oneshot-r2"] if query == "E5" else [f"{query}-oneshot"]
    else:
        if query == "E4":
            final = f"{query}-{system}-final"
            return [t for t in (final, f"{final}-r2", f"{final}-r3") if t in runs]
        prefix = f"{query}-{system}-fix" if query == "E2" else f"{query}-{system}"
        tags = [f"{prefix}-r{i}" for i in (1, 2, 3)]
    return [t for t in tags if t in runs]


def fmt(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def main() -> None:
    runs, grades = load_runs(), load_grades()
    lines = ["# Результати експерименту ЛР 1", "",
             "Модель: gemini-3.1-flash-lite (безкоштовний рівень Gemini API). Оцінки: кожну відповідь "
             "порівняно з фактами environment.py (grades.csv).", "",
             "Запити E1, E3, E5 тричі виконано до останньої правки інструкцій (правило про A11 для "
             "запиту E4); після правки кожен повторено один раз (мітки -final), результат той самий.", "",
             "## Таблиця 8.3 (середнє за 3 повтори; one-shot - один прогін)", "",
             "| № | Тип | Система | Правильність | Обґрунт. | Галюц. | Виклики LLM | Дії | Час, с | Токени |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for n, (query, qtype) in enumerate(TYPES.items(), start=1):
        for system, title in SYSTEMS.items():
            tags = final_tags(query, system, runs)
            g = [grades[t] for t in tags]
            corr = statistics.mean(int(x["correctness"]) for x in g)
            grounded = "/".join(sorted(Counter(x["grounded"] for x in g)))
            halluc = sum(x["hallucination"] == "так" for x in g)
            r = [runs[t] for t in tags]
            lines.append(
                f"| {n} | {qtype} | {title} | {fmt(corr)} | {grounded} | "
                f"{'так' if halluc else 'ні'}{f' ({halluc}/{len(g)})' if len(g) > 1 and halluc else ''} | "
                f"{fmt(statistics.mean(x['llm'] for x in r))} | {fmt(statistics.mean(x['actions'] for x in r))} | "
                f"{fmt(statistics.mean(x['seconds'] for x in r))} | {round(statistics.mean(x['tokens'] for x in r))} |")

    lines += ["", "## Середнє за п'ятьма запитами", "",
              "| Система | Правильність | Виклики LLM | Дії | Час, с | Токени |", "|---|---|---|---|---|---|"]
    for system, title in SYSTEMS.items():
        per_query = [[runs[t] for t in final_tags(q, system, runs)] for q in TYPES]
        corr = [statistics.mean(int(grades[t]["correctness"]) for t in final_tags(q, system, runs)) for q in TYPES]
        mean = {k: statistics.mean(statistics.mean(x[k] for x in r) for r in per_query)
                for k in ("llm", "actions", "seconds", "tokens")}
        lines.append(f"| {title} | {fmt(statistics.mean(corr))} | {fmt(mean['llm'])} | {fmt(mean['actions'])} | "
                     f"{fmt(mean['seconds'])} | {round(mean['tokens'])} |")

    lines += ["", "## Відтворюваність (3 повтори)", "",
              "| Запит | Система | Траєкторії збігаються | Правильність r1/r2/r3 | Виклики LLM (мін-макс) | Час, с (мін-макс) |",
              "|---|---|---|---|---|---|"]
    for query in TYPES:
        for system in ("agent", "adk"):
            tags = final_tags(query, system, runs)
            paths = {tuple(runs[t]["path"]) for t in tags}
            corr = "/".join(grades[t]["correctness"] for t in tags)
            llm = [runs[t]["llm"] for t in tags]
            sec = [runs[t]["seconds"] for t in tags]
            lines.append(f"| {query} ({TYPES[query]}) | {SYSTEMS[system]} | "
                         f"{'так' if len(paths) == 1 else f'ні ({len(paths)} варіанти)'} | {corr} | "
                         f"{min(llm)}-{max(llm)} | {fmt(min(sec))}-{fmt(max(sec))} |")

    lines += ["", "## Усі прогони", "",
              "| Мітка | Виклики LLM | Дії | Час, с | Зупинка | Траєкторія | Прав. | Обґр. | Галюц. | Примітка |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for tag, r in runs.items():
        g = grades.get(tag, {})
        lines.append(f"| {tag} | {r['llm']} | {r['actions']} | {fmt(r['seconds'])} | {r['stop']} | "
                     f"{' → '.join(r['path']) or '-'} | {g.get('correctness', '')} | "
                     f"{g.get('grounded', '')} | {g.get('hallucination', '')} | {g.get('note', '')} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written {OUT.relative_to(ROOT)}: {len(runs)} runs")


if __name__ == "__main__":
    main()

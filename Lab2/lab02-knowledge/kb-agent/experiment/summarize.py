"""Зведення експерименту з трасувань: python -m experiment.summarize"""

import csv
import json
from pathlib import Path

from eval.citations import check_file

HERE = Path(__file__).parent
TYPES = ["A", "B", "C", "D", "E"]
SYSTEMS = ["oneshot", "rag", "agent"]


def _tokens(data: dict) -> int:
    usages = [data.get("usage")] + [r.get("usage") for r in data.get("trace", [])]
    return sum(v or 0 for u in usages if u for v in u.values())


def load(run: str = "final") -> dict[str, dict]:
    with open(HERE / "grades.csv", encoding="utf-8") as f:
        grades = {r["file"]: r for r in csv.DictReader(f) if r["run"] == run}
    rows = {}
    for path in sorted((HERE / run).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        cit, grade = check_file(str(path)), grades.get(path.stem, {})
        rows[path.stem] = {
            "goal": data["goal"], "answer": data["final_answer"], "trace": data["trace"],
            "llm": data["llm_calls"], "emb": data["embedding_calls"],
            "seconds": data["seconds"], "tokens": _tokens(data),
            "cited": cit["cited"], "valid": cit["valid"],
            "correct": int(grade["correctness_0_2"]) if grade else None,
            "outside": grade.get("facts_outside_notes"), "comment": grade.get("comment")}
    return rows


def main() -> None:
    rows = load()
    print(f"{'запит':<12}{'прав.':>6}{'посил.':>8}{'LLM':>5}{'emb':>5}{'с':>7}{'токени':>8}")
    for q in TYPES:
        for s in SYSTEMS:
            r = rows[f"{q}-{s}"]
            print(f"{q + '-' + s:<12}{r['correct']:>6}{r['valid']:>5}/{r['cited']}"
                  f"{r['llm']:>5}{r['emb']:>5}{r['seconds']:>7}{r['tokens']:>8}")
    for s in SYSTEMS:
        part = [rows[f"{q}-{s}"] for q in TYPES]
        mean = {k: sum(r[k] for r in part) / len(part)
                for k in ("correct", "llm", "seconds", "tokens")}
        print(s, {k: round(v, 2) for k, v in mean.items()})


if __name__ == "__main__":
    main()

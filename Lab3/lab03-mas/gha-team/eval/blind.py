"""Підготовка сліпої ручної оцінки (МВ, крок 10).

uv run python -m eval.blind
-> eval/blind/<id>_A.md, <id>_B.md без розділу «Рішення» і без ознак системи,
   eval/blind/scores.csv для оцінок 0-2, ключ eval/blind_key.json.
Ключ відкривайте лише після того, як заповните scores.csv.
"""

import csv
import json
import random
import re
from pathlib import Path

HERE = Path(__file__).parent
SECRET_LINES = re.compile(r"(?ms)^## Рішення\n.*")  # розділ «Рішення» до кінця файла


def anonymize(report: str) -> str:
    return SECRET_LINES.sub("", report).rstrip() + "\n"


def build_blind_set(
    reports: Path, out: Path, seed: int = 2026
) -> dict[str, dict[str, str]]:
    rng = random.Random(seed)
    out.mkdir(exist_ok=True)
    key: dict[str, dict[str, str]] = {}
    ids = sorted(
        {p.stem.rsplit("_", 1)[0] for p in reports.glob("*_team.md")}
        & {p.stem.rsplit("_", 1)[0] for p in reports.glob("*_solo.md")}
    )
    for request_id in ids:
        systems = ["team", "solo"]
        rng.shuffle(systems)
        key[request_id] = {}
        for label, system in zip("AB", systems, strict=True):
            text = (reports / f"{request_id}_{system}.md").read_text(encoding="utf-8")
            (out / f"{request_id}_{label}.md").write_text(
                anonymize(text), encoding="utf-8"
            )
            key[request_id][label] = system
    with open(out / "scores.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "variant", "quality_0_2", "comment"])
        for request_id in ids:
            for label in "AB":
                writer.writerow([request_id, label, "", ""])
    return key


def main() -> None:
    key = build_blind_set(HERE / "reports", HERE / "blind")
    (HERE / "blind_key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    print(f"blind set: {len(key)} requests -> {HERE / 'blind'}; key: blind_key.json")


if __name__ == "__main__":
    main()

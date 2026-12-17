"""Переносить оцінки з ratings.csv у журнал і зберігає журнал у runs.csv.

uv run python -m eval.apply_ratings

Оцінка 1: відповідь правильна або workflow можна покласти в репозиторій без виправлень;
0: потрібне виправлення.
"""

import csv
import json
import os
from pathlib import Path

import kb.config  # noqa: F401  завантажує .env
from workbench.storage import HistoryStore

HERE = Path(__file__).parent


def main() -> None:
    history = HistoryStore(os.getenv("WORKBENCH_DB", "workbench.db"))
    with open(HERE / "ratings.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            saved = HERE / "runs" / f"{row['id']}.json"  # для інтерфейсу id - це run_id журналу
            run_id = json.loads(saved.read_text("utf-8"))["run_id"] if saved.exists() else row["id"]
            history.rate(run_id, int(row["rating_0_1"]))
    rows = history.list(limit=1000)
    with open(HERE / "runs.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(reversed(rows))
    print(history.summary())


if __name__ == "__main__":
    main()

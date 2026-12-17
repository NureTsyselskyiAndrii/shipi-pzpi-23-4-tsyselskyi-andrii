"""Розрахунковий час задач UC1, UC2, UC4 за моделлю KLM (Card, Moran, Newell, 1980).

uv run python -m eval.klm        # друкує таблицю і оновлює eval/klm.csv

Це розрахунок, а не спостереження: KLM описує досвідченого користувача без помилок і не
враховує читання відповіді чи перевірки YAML. Юзабіліті-сесій він не замінює.
"""

import csv
import statistics
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
# секунди: натискання клавіші, наведення миші, кнопка миші, рука між мишею і клавіатурою, рішення
OPERATORS = {"K": 0.28, "P": 1.10, "B": 0.10, "H": 0.40, "M": 1.35}
CLICK = "PBB"
SCROLL = "PBPB"  # перетягнути смугу прокрутки: навести, натиснути, перевести, відпустити
SAVE_S = 0.25  # відповідь застосунку на збереження: медіана п'яти вимірів у браузері
QUESTION = "Якщо позначити пароль у Terraform як sensitive, чи буде його десь видно?"
REQUEST = (
    "Для кожного pull request перевіряти формат і правильність коду Terraform "
    "у каталозі environments/dev."
)


@dataclass(frozen=True)
class Step:
    action: str
    operators: str = ""
    text: str = ""  # текст, який набирає користувач
    response: float = 0.0  # очікування системи (оператор R)

    @property
    def typing(self) -> float:
        return len(self.text) * OPERATORS["K"]

    @property
    def total(self) -> float:
        return sum(OPERATORS[o] for o in self.operators) + self.typing + self.response


def responses(path: Path = HERE / "runs.csv") -> dict[str, float]:
    """Середній час відповіді зі справжніх запусків; відхилені запити не рахуються."""
    with path.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["stop_reason"] != "rejected"]
    return {
        kind: statistics.mean(float(r["seconds"]) for r in rows if r["kind"] == kind)
        for kind in ("ask", "team")
    }


def tasks(response: dict[str, float]) -> dict[str, list[Step]]:
    return {
        "UC1": [
            Step("перейти в поле питання", "M" + CLICK + "H"),
            Step("набрати питання і натиснути Enter", "MK", QUESTION),
            Step("дочекатися відповіді", response=response["ask"]),
            Step("відкрити нотатку за посиланням", "HM" + CLICK),
        ],
        "UC2": [
            Step("відкрити вкладку", "M" + CLICK),
            Step("перейти в поле опису", CLICK + "H"),
            Step("набрати опис workflow", "M", REQUEST),
            Step("запустити команду", "HM" + CLICK),
            Step("дочекатися результату", response=response["team"]),
            Step("прокрутити до кнопок", "M" + SCROLL),
            Step("завантажити файл", "M" + CLICK),
        ],
        "UC4": [
            Step("прокрутити до перевірки людиною", "M" + SCROLL),
            Step("ввести ім'я", CLICK + "HM", "Іваненко"),
            Step("поставити позначку", "HM" + CLICK),
            Step("зберегти", "M" + CLICK, response=SAVE_S),
        ],
    }


def summary() -> list[dict]:
    rows = []
    for name, steps in tasks(responses()).items():
        total = sum(s.total for s in steps)
        typing = sum(s.typing for s in steps)
        waiting = sum(s.response for s in steps)
        rows.append(
            {
                "task": name,
                "actions": round(total - typing - waiting, 1),
                "typing": round(typing, 1),
                "waiting": round(waiting, 1),
                "total": round(total, 1),
            }
        )
    return rows


def main() -> None:
    rows = summary()
    with (HERE / "klm.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(*(f"{key}={value}" for key, value in row.items()))


if __name__ == "__main__":
    main()

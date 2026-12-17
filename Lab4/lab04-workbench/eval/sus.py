"""System Usability Scale (Brooke, 1996): 10 тверджень, відповіді 1-5.

Запуск: uv run python -m eval.sus eval/sus_responses.csv
CSV: respondent,q1,...,q10 (шаблон - eval/sus_responses.csv)
"""

import csv
import statistics
import sys


def sus_score(answers: list[int]) -> float:
    """Непарні твердження позитивні (відповідь - 1), парні негативні (5 - відповідь)."""
    if len(answers) != 10 or not all(1 <= a <= 5 for a in answers):
        raise ValueError("SUS needs 10 answers in range 1..5")
    total = sum(a - 1 if i % 2 == 0 else 5 - a for i, a in enumerate(answers))
    return total * 2.5


def read_scores(path: str) -> dict[str, float]:
    """Оцінки учасників; рядки шаблону без відповідей пропускаються."""
    scores = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            answers = [row.get(f"q{i}", "").strip() for i in range(1, 11)]
            if not any(answers):
                continue
            scores[row["respondent"]] = sus_score([int(a) for a in answers])
    return scores


def main(path: str) -> None:
    scores = read_scores(path)
    if not scores:
        print("Немає заповнених анкет.")
        return
    for respondent, score in scores.items():
        print(f"{respondent}: {score:.1f}")
    print(f"\nSUS mean = {statistics.mean(scores.values()):.1f}, n = {len(scores)}")


if __name__ == "__main__":
    main(sys.argv[1])

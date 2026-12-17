"""Розрахунок KLM: контрольний приклад і частини суми."""

import pytest

from eval.klm import Step, summary, tasks


def test_known_example():
    # видалення файла через меню: 3P + 2B + 2M = 6,2 с
    assert Step("", "PPPBBMM").total == pytest.approx(6.2)


def test_typing_and_waiting_are_counted():
    assert Step("", "", "abcd", 2.0).total == pytest.approx(4 * 0.28 + 2.0)
    steps = tasks({"ask": 3.0, "team": 10.0})
    assert sum(s.response for s in steps["UC2"]) == 10.0
    for row in summary():
        parts = row["actions"] + row["typing"] + row["waiting"]
        assert row["total"] == pytest.approx(parts, abs=0.2)

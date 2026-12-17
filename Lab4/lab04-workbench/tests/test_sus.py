"""Обчислення SUS (на відомих значеннях, без даних учасників)."""

import pytest

from eval.sus import read_scores, sus_score


def test_sus_score_bounds_and_control_question():
    assert sus_score([5, 1] * 5) == 100.0
    assert sus_score([1, 5] * 5) == 0.0
    assert sus_score([3] * 10) == 50.0
    assert sus_score([4, 2] * 5) == 75.0  # контрольне запитання 13 МВ
    for bad in ([3] * 9, [0] + [3] * 9, [6] + [3] * 9):
        with pytest.raises(ValueError):
            sus_score(bad)


def test_read_scores_skips_empty_template_rows(tmp_path):
    path = tmp_path / "sus.csv"
    path.write_text(
        "respondent,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\nA,4,2,4,2,4,2,4,2,4,2\nB,,,,,,,,,,\n",
        encoding="utf-8",
    )
    assert read_scores(str(path)) == {"A": 75.0}

"""Оцінювання пошуку, перевірка посилань і перевірка сховища без звернень до API."""

from eval.citations import check_citations
from eval.eval_retrieval import evaluate, suggest_threshold
from kb.lint_vault import lint_vault
from kb.store import Hit

OBS = ['<fragment source="[[Scrum#Спринт]]" path="Процес/Scrum.md" distance="0.3">\n'
       "Спринт триває не більше місяця.\n</fragment>"]


def test_citations_grounded():
    result = check_citations("Спринт до місяця [[Scrum#Спринт]]. Див. [[Scrum|Скрам]].", OBS)
    assert result == {"cited": 2, "valid": 2, "invalid": [], "valid_share": 1.0,
                      "grounded": True}


def test_citations_invented_source():
    result = check_citations("WIP-ліміт [[Kanban#WIP-ліміти]].", OBS)
    assert result["grounded"] is False and result["invalid"] == ["Kanban#WIP-ліміти"]


def test_answer_without_citations_is_not_grounded():
    assert check_citations("Відповідь без джерел.", OBS)["grounded"] is False


class FakeStore:
    """Фіксовані результати пошуку: перевіряємо арифметику метрик."""

    def __init__(self, results: dict[str, list[tuple[str, float]]]):
        self.results = results

    def search(self, query: str, k: int = 4, tag=None) -> list[Hit]:
        return [Hit(path=p, title=p, heading=p, text="", distance=d)
                for p, d in self.results[query][:k]]


def test_hit_at_k_and_mrr_for_ranks_1_3_and_missing():
    store = FakeStore({
        "q1": [("A.md", 0.20), ("X.md", 0.50)],
        "q2": [("X.md", 0.30), ("Y.md", 0.35), ("B.md", 0.40)],
        "q3": [("X.md", 0.30), ("Y.md", 0.60)],
        "out": [("X.md", 0.30)],
    })
    cases = [{"query": "q1", "expected": ["A.md"]}, {"query": "q2", "expected": ["B.md"]},
             {"query": "q3", "expected": ["C.md"]}, {"query": "out", "expected": []}]
    report = evaluate(store, cases, k=4, max_distance=0.45)
    assert report["hit_at_k"] == 0.667                     # 2 з 3
    assert report["mrr"] == 0.444                          # (1 + 1/3 + 0) / 3
    assert [r["rank"] for r in report["rows"]] == [1, 3, None, None]
    assert report["out_of_scope_accepted"] == 1            # 0.30 <= 0.45
    assert report["max_correct_distance"] == 0.4
    assert "перетинаються" in suggest_threshold(report)    # 0.40 >= 0.30


def test_threshold_gap_is_found():
    report = {"max_correct_distance": 0.38, "min_out_of_scope_distance": 0.52}
    assert "0.45" in suggest_threshold(report)


def test_lint_accepts_fixture_notes(vault):
    report = lint_vault(vault)
    assert report.notes == 7 and len(report.folders) == 4
    assert report.errors == ["нотаток 7, потрібно не менше 15"]   # лише обсяг фікстури


def test_lint_detects_problems(vault):
    bad = vault / "Процес" / "Чернетка.md"
    bad.write_text("---\ntags: []\n---\n# Чернетка\n\nБез розділів. "
                   "api_key = 'ABCDEFGHIJKLMNOP1234'\n", encoding="utf-8")
    errors = "\n".join(lint_vault(vault).errors)
    for expected in ("'tags'", "'source'", "менше двох розділів", "немає жодного вікі-посилання",
                     "Процес/Чернетка.md: ізольована нотатка", "secret/token"):
        assert expected in errors

"""Оцінювання пошуку: hit@k, MRR і калібрування порогу відстані.

Запуск: uv run python -m eval.eval_retrieval [-k 4] [--set eval/retrieval_set.json]
Результати: eval/results.json і таблиця калібрування eval/calibration.md.
"""

import argparse
import json
from pathlib import Path

from kb.store import KnowledgeStore

SET_PATH = Path(__file__).with_name("retrieval_set.json")


def evaluate(store: KnowledgeStore, cases: list[dict], k: int,
             max_distance: float) -> dict:
    rows, hits_at_k, reciprocal = [], 0, 0.0
    in_scope = [c for c in cases if c["expected"]]
    false_accepts = false_rejects = 0
    for case in cases:
        hits = store.search(case["query"], k)
        paths = [h.path for h in hits]
        best = hits[0].distance if hits else None
        correct = None                                # відстань першої правильної нотатки
        if case["expected"]:
            ranks = [paths.index(p) + 1 for p in case["expected"] if p in paths]
            rank = min(ranks) if ranks else None
            hits_at_k += rank is not None
            reciprocal += 1 / rank if rank else 0.0
            if rank:
                correct = hits[rank - 1].distance
            false_rejects += correct is None or correct > max_distance
        else:                                         # запит поза базою знань
            rank = None
            false_accepts += best is not None and best <= max_distance
        rows.append({"query": case["query"], "expected": case["expected"],
                     "top": paths[:3], "rank": rank,
                     "best_distance": round(best, 3) if best is not None else None,
                     "correct_distance": round(correct, 3) if correct is not None else None})
    n = len(in_scope) or 1
    correct_d = [r["correct_distance"] for r in rows if r["correct_distance"] is not None]
    outside_d = [r["best_distance"] for r in rows
                 if not r["expected"] and r["best_distance"] is not None]
    return {"k": k, "cases": len(cases), "in_scope": len(in_scope),
            "hit_at_k": round(hits_at_k / n, 3), "mrr": round(reciprocal / n, 3),
            "max_distance": max_distance,
            "out_of_scope_accepted": false_accepts,
            "in_scope_rejected": false_rejects,
            "max_correct_distance": max(correct_d) if correct_d else None,
            "min_out_of_scope_distance": min(outside_d) if outside_d else None,
            "rows": rows}


def suggest_threshold(report: dict) -> str:
    """Поріг обирають між максимумом відстаней правильних результатів і мінімумом
    найкращих відстаней запитів поза базою (МВ, крок 9)."""
    high, low = report["max_correct_distance"], report["min_out_of_scope_distance"]
    if high is None or low is None:
        return "недостатньо даних для калібрування"
    if high < low:
        return (f"проміжок ({high}; {low}) існує; середина {round((high + low) / 2, 3)} "
                "розділяє запити без помилок")
    return (f"діапазони перетинаються: max правильних {high} >= min поза базою {low}; "
            "поріг не розділить їх без помилок - покращуйте нотатки або розбиття")


def calibration_table(report: dict) -> str:
    lines = ["| Запит | Тип | Ранг правильної нотатки | Відстань правильної | "
             "Найкраща відстань | Не далі порогу? |",
             "|---|---|---|---|---|---|"]
    for r in report["rows"]:
        kind = "у базі" if r["expected"] else "поза базою"
        dist = r["correct_distance"] if r["expected"] else r["best_distance"]
        below = "-" if dist is None else ("так" if dist <= report["max_distance"] else "ні")
        lines.append(f"| {r['query']} | {kind} | {r['rank'] or '-'} | "
                     f"{r['correct_distance'] if r['correct_distance'] is not None else '-'} | "
                     f"{r['best_distance']} | {below} |")
    return "\n".join(lines)


def main() -> None:
    from kb.config import load_config, make_client
    from kb.embedder import GeminiEmbedder

    parser = argparse.ArgumentParser()
    parser.add_argument("-k", type=int, default=4)
    parser.add_argument("--set", type=Path, default=SET_PATH)
    parser.add_argument("--max-distance", type=float,
                        help="поріг для підрахунку (типово KB_MAX_DISTANCE з .env)")
    args = parser.parse_args()
    cfg = load_config()
    embedder = GeminiEmbedder(cfg.embed_model, cfg.embed_dim)
    store = KnowledgeStore(embedder, cfg.collection, client=make_client(cfg))
    threshold = args.max_distance if args.max_distance is not None else cfg.max_distance
    report = evaluate(store, json.loads(args.set.read_text(encoding="utf-8")),
                      args.k, threshold)
    report["embedder"] = embedder.name
    report["embedding_calls"] = embedder.calls
    print(f"{'rank':>4}  {'corr':>5}  {'best':>5}  query")
    for r in report["rows"]:
        print(f"{str(r['rank']):>4}  {str(r['correct_distance']):>5}  "
              f"{str(r['best_distance']):>5}  {r['query']}")
    print(f"\nhit@{report['k']} = {report['hit_at_k']}, MRR = {report['mrr']}, "
          f"out-of-scope accepted at {threshold}: {report['out_of_scope_accepted']}, "
          f"in-scope rejected: {report['in_scope_rejected']}")
    print(f"threshold: {suggest_threshold(report)}")
    out = Path(__file__).parent
    (out / "results.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "calibration.md").write_text(
        calibration_table(report) + f"\n\n{suggest_threshold(report)}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

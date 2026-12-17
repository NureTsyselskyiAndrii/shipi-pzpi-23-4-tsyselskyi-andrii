"""Перевірка обґрунтованості: чи кожне посилання [[...]] у відповіді
веде на джерело, яке агент справді отримав у спостереженнях.

Запуск: uv run python -m eval.citations traces/trace_....json [ще файли ...]
Працює і з трасуваннями агента, і з файлами rag_*.json (той самий формат).
"""

import json
import re
import sys

CITATION = re.compile(r"\[\[([^\]]+)\]\]")
SOURCE = re.compile(r'source="\[\[([^\]]+)\]\]"')


def _plain(link: str) -> str:
    """[[Нотатка#Розділ|підпис]] -> Нотатка#Розділ."""
    return link.split("|")[0].strip()


def check_citations(answer: str, observations: list[str]) -> dict:
    cited = [_plain(c) for c in CITATION.findall(answer or "")]
    sources = {s for obs in observations for s in SOURCE.findall(obs or "")}
    titles = {s.split("#")[0] for s in sources}
    # посилання на нотатку без розділу теж зараховуємо, якщо нотатку отримано
    valid = [c for c in cited if c in sources or c.split("#")[0] in titles]
    return {"cited": len(cited), "valid": len(valid),
            "invalid": sorted(set(cited) - set(valid)),
            "valid_share": round(len(valid) / len(cited), 3) if cited else 0.0,
            "grounded": bool(cited) and len(valid) == len(cited)}


def check_file(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    observations = [r["observation"] for r in data.get("trace", []) if r.get("observation")]
    return check_citations(data.get("final_answer") or "", observations)


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: python -m eval.citations traces/<file>.json [...]")
    results = {path: check_file(path) for path in sys.argv[1:]}
    if len(results) == 1:
        print(json.dumps(next(iter(results.values())), ensure_ascii=False))
    else:
        print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Перегляд записів колекції в терміналі: python -m kb.browse [--note частина_назви]

Заміна команди chroma browse: вона (CLI 1.4.4) звертається до операції /search, яку
локальний Chroma не реалізує і відповідає 501 Not Implemented.
"""

import argparse


def rows(store, note: str | None = None) -> list[dict]:
    data = store.col.get(include=["documents", "metadatas"])
    items = [{"id": i, "heading": m["heading"].split(" > ")[-1],
              "tags": ", ".join(m.get("tags") or []), "hash": m["note_hash"][:8],
              "chars": len(d)}
             for i, d, m in zip(data["ids"], data["documents"], data["metadatas"],
                                strict=True)]
    if note:
        items = [r for r in items if note.casefold() in r["id"].casefold()]
    return sorted(items, key=lambda r: r["id"])


def main() -> None:
    from .config import load_config, make_client
    from .embedder import GeminiEmbedder
    from .store import KnowledgeStore

    parser = argparse.ArgumentParser(description="Записи колекції Chroma")
    parser.add_argument("--note", help="показати лише нотатки з таким текстом у шляху")
    args = parser.parse_args()
    cfg = load_config()
    store = KnowledgeStore(GeminiEmbedder(cfg.embed_model, cfg.embed_dim),
                           cfg.collection, client=make_client(cfg))
    shown = rows(store, args.note)
    for r in shown:
        print(f"{r['id']}\n    {r['heading']}  [{r['tags']}]  "
              f"{r['chars']} chars, note {r['hash']}")
    print(f"\n{len(shown)} of {store.count()} records, embedder "
          f"{store.col.metadata['embedder']}, space cosine")


if __name__ == "__main__":
    main()

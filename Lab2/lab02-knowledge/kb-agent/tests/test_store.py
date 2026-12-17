import chromadb
import pytest

from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import EmbedderMismatch, KnowledgeStore
from tests.conftest import FIXTURE_NOTES


def test_index_then_search(vault, store):
    report = index_vault(vault, store)
    assert report.added == FIXTURE_NOTES and store.count() == report.chunks
    hits = store.search("WIP-ліміти Kanban", k=3)
    assert hits[0].path == "Процес/Kanban.md"
    assert hits[0].distance <= hits[-1].distance


def test_incremental_reindex(vault, store):
    first = index_vault(vault, store)
    calls = store.embedder.calls
    again = index_vault(vault, store)                         # нічого не змінилося
    assert (again.added, again.updated, again.unchanged, again.deleted) == (0, 0, FIXTURE_NOTES, 0)
    assert store.embedder.calls == calls                      # жодного запиту до моделі
    assert store.count() == first.chunks

    note = vault / "Архітектура" / "ADR.md"
    note.write_text(note.read_text(encoding="utf-8") + "\nНовий абзац.\n", encoding="utf-8")
    (vault / "Релізи" / "Конвенція комітів.md").unlink()
    report = index_vault(vault, store)
    assert (report.updated, report.deleted, report.unchanged) == (1, 1, FIXTURE_NOTES - 2)
    assert "Релізи/Конвенція комітів.md" not in store.indexed_hashes()
    assert store.col.get(where={"path": "Релізи/Конвенція комітів.md"})["ids"] == []


def test_shortened_note_leaves_no_stale_chunks(vault, store):
    index_vault(vault, store)
    note = vault / "Процес" / "Scrum.md"
    note.write_text("---\ntags: [процес]\n---\n# Scrum\n\nОдин абзац.\n", encoding="utf-8")
    index_vault(vault, store)
    assert store.col.get(where={"path": "Процес/Scrum.md"})["ids"] == ["Процес/Scrum.md::0"]


def test_tag_filter(vault, store):
    index_vault(vault, store)
    hits = store.search("правила", k=5, tag="релізи")
    assert hits and all(h.path.startswith("Релізи/") for h in hits)


def test_embedder_mismatch_is_detected(tmp_path):
    client = chromadb.PersistentClient(path=str(tmp_path / "db"))
    KnowledgeStore(HashEmbedder(dim=256), "kb_one", client=client)
    with pytest.raises(EmbedderMismatch):
        KnowledgeStore(HashEmbedder(dim=128), "kb_one", client=client)


def test_browse_lists_records(vault, store):
    from kb.browse import rows
    report = index_vault(vault, store)
    assert len(rows(store)) == report.chunks
    assert all("ADR" in r["id"] for r in rows(store, "adr"))

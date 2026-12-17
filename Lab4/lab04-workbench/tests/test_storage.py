"""Журнал запусків SQLite."""

import sqlite3

import pytest

from workbench.storage import HistoryStore


def test_history_metrics(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    a = store.add("ask", "питання", "відповідь", 2, 100, 1.5)
    t = store.add("team", "запит", "звіт", 6, 900, 10.5, "approved", {"drafts": 1})
    store.add("team", "запит 2", "звіт", 4, 500, 6.0, "max_drafts")
    store.rate(a, 1)
    store.rate(t, 0)
    store.mark_saved(t, "/vault/Inbox/x.md")
    summary = store.summary()
    assert summary["runs"] == 3 and summary["team_runs"] == 2
    assert summary["avg_calls"] == 4 and summary["tokens"] == 1500
    assert summary["positive_share"] == 0.5 and summary["rated"] == 2  # NULL не рахується
    assert summary["saved"] == 1
    assert store.get(t)["details"] == '{"drafts": 1}'
    assert len(store.list()) == 3
    assert store.list(limit=1)[0]["input"] == "запит 2"  # найновіший першим


def test_history_constraints(tmp_path):
    store = HistoryStore(tmp_path / "h.db")
    with pytest.raises(sqlite3.IntegrityError):
        store.add("deploy", "x", "y", 1, 1, 1.0)  # недопустимий тип запуску
    run_id = store.add("team", "x", "y", 1, 1, 1.0)
    with pytest.raises(sqlite3.IntegrityError):
        store.rate(run_id, 5)  # оцінка лише 0 або 1
    assert store.get(run_id)["rating"] is None
    assert store.get("missing") is None

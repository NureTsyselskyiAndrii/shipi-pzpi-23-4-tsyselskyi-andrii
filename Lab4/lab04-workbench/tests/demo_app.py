"""Демонстраційний режим без ключа API: підмінні моделі й лексичні ембединги.

PYTHONPATH=. uv run streamlit run tests/demo_app.py

Відповіді однакові для всіх учасників юзабіліті-оцінювання і не витрачають квоту.
База знань - тестове сховище з прикладу МВ, а не база знань варіанта.
"""

import streamlit as st

from tests.demo_service import ROOT, demo_service

st.session_state.setdefault("service", st.cache_resource(demo_service)())
exec((ROOT / "streamlit_app.py").read_text(encoding="utf-8"))

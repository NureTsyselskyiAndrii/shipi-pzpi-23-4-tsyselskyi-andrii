"""Фікстури: база знань на тестовому сховищі і сервіс із підмінними моделями.

tests/vault - фікстура з прикладу МВ (практики командної розробки), а не база знань
варіанта: тести не залежать від нотаток, які пише здобувач, і не звертаються до API.
"""

import copy
import shutil
from pathlib import Path

import chromadb
import pytest

from app.agent import build_workflow
from app.kb_assistant import build_kb_assistant
from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools
from tests.fixtures import ANSWER, TEAM_SCRIPT
from tests.scripted import ScriptedLlm, ToolCallingLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore

FIXTURE_VAULT = Path(__file__).parent / "vault"


@pytest.fixture
def vault(tmp_path) -> Path:
    target = tmp_path / "vault"
    shutil.copytree(FIXTURE_VAULT, target)
    return target


@pytest.fixture
def kb_tools(vault, tmp_path) -> KnowledgeTools:
    store = KnowledgeStore(
        HashEmbedder(), "test_kb", client=chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    )
    index_vault(vault, store)
    return KnowledgeTools(store, vault, top_k=3, max_distance=0.9)


@pytest.fixture
def team_model() -> ScriptedLlm:
    return ScriptedLlm(model="scripted", script=copy.deepcopy(TEAM_SCRIPT))


@pytest.fixture
def kb_model() -> ToolCallingLlm:
    return ToolCallingLlm(
        model="scripted",
        calls=[("search_knowledge", {"query": "Semantic Versioning правила версій"})],
        answer=ANSWER,
    )


@pytest.fixture
def service(kb_tools, vault, tmp_path, team_model, kb_model) -> WorkbenchService:
    return WorkbenchService(
        team_agent=build_workflow(team_model, kb_search=kb_tools.search_knowledge),
        kb_agent=build_kb_assistant(kb_model, kb_tools),
        history=HistoryStore(tmp_path / "history.db"),
        vault=vault,
        vault_name="se-handbook",
    )

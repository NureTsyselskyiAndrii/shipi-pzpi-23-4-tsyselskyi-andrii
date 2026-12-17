"""Команда агентів ЛР 3 + вузол контексту з бази знань ЛР 2."""

import os
from collections.abc import Callable

from google.adk import Context, Workflow
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import gate, intake, publish, reject, yaml_check

DEFAULT_MODEL = "gemini-3.8-flash"
NO_KB = "NOT_FOUND: no knowledge base"

KbSearch = Callable[[str], str]


def build_workflow(model: BaseLlm | str, kb_search: KbSearch | None = None) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")  # чекає на обидві паралельні гілки

    def retrieve_context(ctx: Context, node_input):
        """Детермінований RAG-крок: правила команди з бази знань до pipeline_writer.

        Запит до бази знань завжди один - текст запиту користувача, тому окремий
        виклик моделі для його формулювання не потрібен.
        """
        request = ctx.state.get("request", "")
        try:
            ctx.state["kb_context"] = kb_search(request) if kb_search else NO_KB
        except Exception as exc:  # база знань недоступна: команда працює без неї
            ctx.state["kb_context"] = f"NOT_FOUND: knowledge base error ({type(exc).__name__})"
        return node_input

    return Workflow(
        name="gha_team",
        max_concurrency=2,  # не більше двох агентів одночасно
        edges=[
            ("START", intake),
            (intake, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, a["writer"]),
            (a["writer"], yaml_check),
            (yaml_check, {"ok": (a["security"], a["cost"]), "fix": a["writer"]}),
            (a["security"], reviews),
            (a["cost"], reviews),
            (reviews, a["lead"], gate),
            (gate, {"revise": a["writer"], "publish": publish}),
        ],
    )


def gemini() -> Gemini:
    """Модель читається під час виклику: .env уже завантажено сервісом."""
    return Gemini(
        model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        retry_options=types.HttpRetryOptions(attempts=3),
    )

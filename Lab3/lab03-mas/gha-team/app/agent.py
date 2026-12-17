"""Мультиагентна система «Команда підготовки workflow GitHub Actions» на графі ADK 2.x."""

import os

from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import gate, intake, publish, reject, yaml_check

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def build_workflow(model: BaseLlm | str) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")  # чекає на обидві паралельні гілки
    return Workflow(
        # Назва збігається з create_params.root_agent_name у agents-cli-manifest.yaml
        name="gha_team",
        max_concurrency=2,  # не більше двох агентів одночасно
        edges=[
            ("START", intake),
            (intake, {"ok": a["writer"], "reject": reject}),
            (a["writer"], yaml_check),
            (yaml_check, {"ok": (a["security"], a["cost"]), "fix": a["writer"]}),
            (a["security"], reviews),
            (a["cost"], reviews),
            (reviews, a["lead"], gate),
            (gate, {"revise": a["writer"], "publish": publish}),
        ],
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
)

app = App(root_agent=root_agent, name="app")

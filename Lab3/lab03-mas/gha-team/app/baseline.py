"""Базова лінія: один агент виконує роботу всієї команди за один виклик."""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel

from .agents import LANGUAGE
from .schemas import CostReview, SecurityReview, WorkflowDraft


class SoloResult(BaseModel):
    draft: WorkflowDraft
    security_review: SecurityReview
    cost_review: CostReview


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        instruction=f"""
You are a whole DevOps team in one person. For the request:
1) write ONE GitHub Actions workflow: valid YAML with top-level keys name, on,
   permissions and jobs; 1-4 jobs; every action pinned to a release tag or a full
   commit SHA; least-privilege permissions; credentials only from the secrets
   context; timeout-minutes for every job; list unstated facts as assumptions;
   workflow_yaml is multi-line YAML with real line breaks, never one line;
2) as a security engineer list 0-6 findings about permissions, secrets, third-party
   actions, script injection and risky triggers, with severity and recommendation;
3) as a FinOps-minded CI engineer estimate runner minutes of one run and list
   0-6 ways to reduce them, with impact.
{LANGUAGE}
""",
        output_schema=SoloResult,
        output_key="solo",
    )


def flatten_solo(state: dict, request: str = "") -> dict:
    """Стан solo -> ті самі ключі, що й у команди, щоб застосувати однакові метрики."""
    from .nodes import workflow_issues

    solo = state.get("solo") or {}
    draft = solo.get("draft") or {}
    return {
        "request": request,
        "draft": draft,
        "security_review": solo.get("security_review") or {},
        "cost_review": solo.get("cost_review") or {},
        "verdict": {"decision": "-", "comments": []},
        "drafts": 1,
        "stop_reason": "single call",
        "format_issues": workflow_issues(draft.get("workflow_yaml", ""))
        if draft
        else [],
    }

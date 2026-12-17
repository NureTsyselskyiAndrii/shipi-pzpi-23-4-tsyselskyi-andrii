"""Альтернативна архітектура: координатор сам вирішує, кого з експертів залучити.

На відміну від графа маршрут тут обирає LLM під час виконання (просунутий крок 12).
"""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE


def build_coordinator(model: BaseLlm | str) -> Agent:
    def expert(name: str, description: str, focus: str) -> Agent:
        return Agent(
            name=name,
            model=model,
            description=description,
            mode="single_turn",
            instruction=f"You are a {focus}. Answer the delegated request briefly "
            f"and concretely, max 8 bullet points or one YAML file. {LANGUAGE}",
        )

    experts = [
        expert(
            "pipeline_expert",
            "Writes GitHub Actions workflows in YAML.",
            "DevOps engineer who writes GitHub Actions workflows",
        ),
        expert(
            "security_expert",
            "Finds CI/CD security risks: permissions, secrets, "
            "unpinned actions, script injection.",
            "CI/CD security engineer",
        ),
        expert(
            "cost_expert",
            "Estimates runner minutes and proposes savings.",
            "FinOps-minded CI engineer",
        ),
    ]
    return Agent(
        name="coordinator",
        model=model,
        instruction=f"""
You coordinate a team of experts: pipeline_expert, security_expert, cost_expert.
For the user's request call only the experts whose competence is needed,
pass each of them a focused request, then merge their answers into one
consistent reply. Do not answer expert questions yourself. Call each expert at most once.
{LANGUAGE}
""",
        sub_agents=experts,
    )

"""Контракти даних між агентами: кожен агент повертає JSON за схемою."""

from typing import Literal

from pydantic import BaseModel, Field


class WorkflowDraft(BaseModel):
    file_name: str = Field(
        description="Workflow file name for .github/workflows, e.g. ci.yml"
    )
    workflow_yaml: str = Field(
        description="The complete GitHub Actions workflow as plain YAML text, "
        "without Markdown code fences"
    )
    design_notes: list[str] = Field(
        description="2-6 short notes: triggers, jobs and key decisions"
    )
    assumptions: list[str] = Field(
        description="Facts about the repository that the request does not state"
    )


class SecurityFinding(BaseModel):
    category: Literal[
        "permissions",
        "secrets",
        "supply_chain",
        "script_injection",
        "triggers",
        "other",
    ]
    severity: Literal["high", "medium", "low"]
    issue: str = Field(
        description="What is wrong in this workflow, with the job or step"
    )
    recommendation: str = Field(description="Concrete change that fixes the issue")


class SecurityReview(BaseModel):
    least_privilege_permissions: bool = Field(
        description="True if GITHUB_TOKEN permissions are explicitly restricted"
    )
    findings: list[SecurityFinding] = Field(
        description="0-6 findings that follow from this workflow"
    )


class CostFinding(BaseModel):
    impact: Literal["high", "medium", "low"]
    issue: str = Field(description="What wastes runner minutes, with the job or step")
    recommendation: str = Field(description="Concrete change that saves minutes")


class CostReview(BaseModel):
    estimated_minutes_per_run: int = Field(
        ge=0, le=600, description="Rough estimate of runner minutes for one run"
    )
    findings: list[CostFinding] = Field(
        description="0-6 ways to reduce runner minutes for this workflow"
    )


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(
        description="At most 5 specific changes the pipeline writer must make"
    )

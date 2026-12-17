"""Координатор: делегування, яке обирає модель (тут - сценарій)."""

import asyncio
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.coordinator import build_coordinator
from run_cli import run_once


class CallingLlm(BaseLlm):
    """Координатор викликає security_expert, експерт відповідає, координатор підсумовує."""

    turn: int = 0

    async def generate_content_async(
        self, llm_request, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(llm_request.config.system_instruction or "")
        if "CI/CD security engineer" in instruction:
            part = types.Part(
                text="- закріпити дії за SHA; permissions: contents: read"
            )
        elif self.turn == 0:
            self.turn += 1
            part = types.Part(
                function_call=types.FunctionCall(
                    name="security_expert",
                    args={"request": "Які ризики має workflow з @main?"},
                )
            )
        else:
            part = types.Part(
                text="Підсумок: закріпити дії за версією і обмежити права."
            )
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


def test_coordinator_delegates_to_one_expert():
    result = asyncio.run(
        run_once(
            build_coordinator(CallingLlm(model="scripted")),
            "Які ризики безпеки має workflow з actions/checkout@main?",
        )
    )
    authors = [s["author"] for s in result["trace"]]
    assert "security_expert" in authors
    assert "pipeline_expert" not in authors and "cost_expert" not in authors
    assert result["trace"][-1]["text"].startswith("Підсумок")

"""Компонент прийняття рішень: LLM як політика policy(state) -> action."""

import json
import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from .errors import DecisionError, FatalLLMError, TransientLLMError

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

ACTION_NAMES = "lookup_owasp_risk, suggest_control, finish"

AGENT_INSTRUCTION = """
You are the decision component of a small educational AI agent about the
OWASP Top 10:2025 web application security risks.
You do not chat. On every call you choose exactly one action.

The environment knows the ten risk categories of the 2025 edition.
Their identifiers are "a01" ... "a10" and match the rank: a01 is #1, a10 is #10.

Available actions:
1. lookup_owasp_risk
   Use it when verified information about a specific OWASP Top 10:2025 risk is needed.
   Arguments: {"risk": string}   e.g. "a01", "a05", "a10" or a category name such as "Injection"
2. suggest_control
   Use it when the goal asks how to prevent or mitigate a specific risk.
   Arguments: {"risk": string}   e.g. "a03"
3. finish
   Use it when the verified observations are enough to reach the goal,
   or when the environment reported that the information does not exist.
   Arguments: {"answer": string}   final answer in Ukrainian

Return valid JSON only:
{"action": "lookup_owasp_risk | suggest_control | finish",
 "arguments": {...},
 "decision_summary": "one short sentence: why this action"}

Rules:
- Use only facts from VERIFIED OBSERVATIONS in the final answer about specific risks.
- If an observation starts with NOT_FOUND, say the information is missing; do not invent it.
- If an observation starts with ERROR, fix your previous decision.
- Do not repeat an action with the same argument that is already present in the observations.
- If the goal names a risk by its category name, pass that name as the argument; do not
  convert names to identifiers yourself: the ranks of the 2025 edition differ from 2021.
- A general question that does not name specific risks may be answered with finish at once.
- If the goal names a specific risk, look it up even when you believe it does not exist
  (for example "A11"): only a NOT_FOUND observation confirms that the data is missing.
- decision_summary is one sentence; do not reveal hidden chain-of-thought.
"""

_client: genai.Client | None = None


def get_client() -> genai.Client:
    """Лінива ініціалізація: тести без мережі імпортують модуль без ключа.

    Вбудовані повтори SDK вимкнено (attempts=1): повтори після тимчасових помилок
    робить цикл агента, щоб кожне звернення до моделі враховувалося в llm_calls.
    """
    global _client
    if _client is None:
        _client = genai.Client(  # читає GEMINI_API_KEY з оточення
            http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
        )
    return _client


def build_observation(goal: str, observations: list[str], step: int, max_steps: int) -> str:
    """OBSERVE: формує те, що бачить модель на поточному кроці."""
    known = "\n".join(f"- {item}" for item in observations) or "None yet."
    return (
        f"GOAL:\n{goal}\n\n"
        f"CURRENT STEP: {step} of {max_steps}\n\n"
        f"VERIFIED OBSERVATIONS:\n{known}\n\n"
        f"AVAILABLE ACTIONS: {ACTION_NAMES}\n"
        "Choose the next action."
    )


def parse_decision(text: str | None) -> dict:
    """Перетворює текст відповіді моделі на словник або піднімає DecisionError."""
    try:
        decision = json.loads(text)
    except (json.JSONDecodeError, TypeError) as exc:
        raise DecisionError(f"invalid JSON from model: {exc}") from exc
    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")
    return decision


def classify_api_error(exc: errors.APIError) -> Exception:
    """Розділяє помилки API на тимчасові (варто повторити) і критичні (зупинка)."""
    text = f"{exc.code} {exc.status}: {exc.message}"
    if exc.code == 429 and "PerDay" not in str(exc) and "per day" not in str(exc).lower():
        return TransientLLMError(f"rate limit per minute ({text})")
    if exc.code in (500, 502, 503, 504):
        return TransientLLMError(f"model temporarily unavailable ({text})")
    return FatalLLMError(text)


def usage_of(response: Any) -> dict[str, int | None]:
    """Кількість токенів одного виклику моделі (для аналізу ціни агентності)."""
    meta = getattr(response, "usage_metadata", None)
    return {
        "prompt_tokens": getattr(meta, "prompt_token_count", None),
        "output_tokens": getattr(meta, "candidates_token_count", None),
        "thinking_tokens": getattr(meta, "thoughts_token_count", None),
    }


def get_decision(goal: str, observations: list[str], step: int, max_steps: int) -> dict:
    """REASON: один виклик LLM повертає одне структуроване рішення."""
    prompt = build_observation(goal, observations, step, max_steps)
    try:
        response = get_client().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=AGENT_INSTRUCTION,
                response_mime_type="application/json",
            ),
        )
    except errors.APIError as exc:
        raise classify_api_error(exc) from exc
    get_decision.last_usage = usage_of(response)
    return parse_decision(response.text)


get_decision.last_usage = None

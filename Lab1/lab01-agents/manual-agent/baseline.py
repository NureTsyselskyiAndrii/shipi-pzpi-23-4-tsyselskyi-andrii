"""Базова лінія: один виклик LLM без циклу, дій і середовища."""

from google.genai import errors

from agent.errors import FatalLLMError
from agent.reasoning import MODEL, classify_api_error, get_client, usage_of


def one_shot_answer(goal: str) -> str:
    """Відповідь моделі на запит одним викликом, без інструкції агента і без середовища."""
    try:
        response = get_client().models.generate_content(model=MODEL, contents=goal)
    except errors.APIError as exc:
        raise FatalLLMError(str(classify_api_error(exc))) from exc
    one_shot_answer.last_usage = usage_of(response)
    return response.text


one_shot_answer.last_usage = None

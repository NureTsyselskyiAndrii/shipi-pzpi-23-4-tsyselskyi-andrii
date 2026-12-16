"""Стан агента."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentState:
    """Знімок стану виконання агента на поточному кроці.

    goal          - мета, не змінюється впродовж усіх кроків;
    observations  - перевірені результати дій і повідомлення про помилки рішень;
    trace         - журнал кроків для файла traces/*.json;
    step          - номер поточного кроку циклу (ітерації);
    llm_calls     - кількість звернень до моделі, зокрема повторних після тимчасових помилок;
    actions       - кількість виконаних дій середовища (lookup_owasp_risk, suggest_control);
    finished      - ознака завершення циклу;
    final_answer  - фінальна відповідь (або пояснення причини зупинки);
    stop_reason   - finish | max_steps | max_llm_calls | llm_unavailable;
    executed      - уже виконані дії середовища (дія, нормалізований ризик).
    """

    goal: str
    observations: list[str] = field(default_factory=list)
    trace: list[dict[str, Any]] = field(default_factory=list)
    step: int = 0
    llm_calls: int = 0
    actions: int = 0
    finished: bool = False
    final_answer: str | None = None
    stop_reason: str | None = None
    executed: set[tuple[str, str]] = field(default_factory=set)

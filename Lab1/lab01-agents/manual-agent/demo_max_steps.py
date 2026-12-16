"""Демонстрація відмови «зупинка за MAX_STEPS» (ЛР 1, крок 16).

Середовище змінено тимчасово, лише в пам'яті цього процесу: дію finish прибрано з
білого списку валідатора, тож мета недосяжна - кожна спроба завершити стає
ERROR-спостереженням, і цикл зупиняє ліміт MAX_STEPS. Файли проєкту не змінюються;
наприкінці білий список відновлюється.

Перша спроба (трасування F3a) лише додавала до інструкції тимчасове правило «finish
лише після 12 різних ризиків»; модель його проігнорувала і завершила за 4 кроки.

    uv run python demo_max_steps.py
"""

import time

from agent import validator
from agent.loop import run_agent
from main import save_trace

GOAL = "Порівняй три ризики з найвищими номерами в рейтингу"


def main() -> None:
    finish_arguments = validator.ALLOWED_ACTIONS.pop("finish")  # тимчасова зміна
    try:
        started = time.perf_counter()
        state = run_agent(GOAL)
        seconds = time.perf_counter() - started
    finally:
        validator.ALLOWED_ACTIONS["finish"] = finish_arguments  # повернення конфігурації
    print("\nFINAL ANSWER:\n" + (state.final_answer or ""))
    print(f"\n[agent] steps: {state.step}, LLM calls: {state.llm_calls}, "
          f"actions: {state.actions}, stop: {state.stop_reason}, time: {seconds:.2f} s")
    print(f"trace saved: {save_trace(state, seconds, 'F3-max-steps-demo')}")


if __name__ == "__main__":
    main()

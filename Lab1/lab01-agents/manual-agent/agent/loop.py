"""Оркестрація: цикл Observe -> Reason -> Validate -> Act -> Update -> Evaluate."""

import time
from collections.abc import Callable

from .environment import lookup_owasp_risk, normalize_risk, suggest_control
from .errors import DecisionError, FatalLLMError, TransientLLMError
from .reasoning import get_decision
from .state import AgentState
from .validator import validate_decision

# Найдовша запланована траєкторія - запит типу C: 3 x lookup + finish = 4 кроки.
# Ще 2 кроки - запас на виправлення після ERROR-спостережень. Більший ліміт лише
# витрачав би квоту безкоштовного рівня, якщо модель зациклиться.
MAX_STEPS = 6
# Звернення до моделі, зокрема повторні після тимчасових помилок 503/429 (вартість).
MAX_LLM_CALLS = 8
RETRY_DELAY_S = 5.0

# Функцію рішень передають параметром: у тестах її замінює сценарій без LLM
DecideFn = Callable[[str, list[str], int, int], dict]


def execute_action(decision: dict, state: AgentState) -> str | None:
    """Dispatcher: перетворює перевірене рішення на виклик Python-функції."""
    action = decision["action"]
    args = decision["arguments"]
    if action in ("lookup_owasp_risk", "suggest_control"):
        # Повтор тієї самої дії нічого нового не дає (ЛР 1, експеримент E2: модель п'ять
        # разів поспіль викликала lookup для того самого ризику) - він стає ERROR-спостереженням.
        key = (action, normalize_risk(args["risk"]))
        if key in state.executed:
            raise DecisionError(
                f"repeated action {action}({args['risk']!r}): its result is already in the "
                "observations; choose another risk or finish"
            )
        state.executed.add(key)
    if action == "lookup_owasp_risk":
        state.actions += 1
        return lookup_owasp_risk(args["risk"])
    if action == "suggest_control":
        state.actions += 1
        return suggest_control(args["risk"])
    if action == "finish":
        state.final_answer = args["answer"]
        state.finished = True
        state.stop_reason = "finish"
        return None
    raise DecisionError(f"no handler for action {action!r}")


def print_step(record: dict) -> None:
    print(f"\nSTEP {record['step']}")
    for error in record.get("llm_errors", []):
        print(f"  LLM ERROR:   {error}")
    print(f"  ACTION:      {record['action']} {record['arguments'] or ''}")
    if record.get("decision_summary"):
        print(f"  DECISION:    {record['decision_summary']}")
    if record["observation"] is not None:
        print(f"  OBSERVATION: {record['observation']}")


def _stop(state: AgentState, reason: str, answer: str) -> None:
    state.finished = True
    state.stop_reason = reason
    state.final_answer = answer


def run_agent(goal: str, decide: DecideFn = get_decision, max_steps: int = MAX_STEPS,
              max_llm_calls: int = MAX_LLM_CALLS, retry_delay: float = RETRY_DELAY_S,
              verbose: bool = True) -> AgentState:
    state = AgentState(goal=goal)

    while not state.finished:
        # EVALUATE (бюджет): ліміти перевіряють до нового виклику LLM
        if state.step >= max_steps:
            _stop(state, "max_steps",
                  f"Агент зупинився: вичерпано ліміт кроків ({max_steps}) без фінальної відповіді.")
            break
        if state.llm_calls >= max_llm_calls:
            _stop(state, "max_llm_calls",
                  f"Агент зупинився: вичерпано ліміт викликів моделі ({max_llm_calls}).")
            break

        state.step += 1
        record: dict = {"step": state.step}
        decision: dict | None = None
        parse_error: DecisionError | None = None
        started = time.perf_counter()

        # OBSERVE + REASON: тимчасові помилки API повторюють у межах того самого кроку,
        # кількість спроб обмежена MAX_LLM_CALLS (жодного нескінченного retry).
        while decision is None and parse_error is None and not state.finished:
            if state.llm_calls >= max_llm_calls:
                _stop(state, "max_llm_calls",
                      f"Агент зупинився: вичерпано ліміт викликів моделі ({max_llm_calls}).")
                break
            state.llm_calls += 1
            try:
                decision = decide(state.goal, state.observations, state.step, max_steps)
            except TransientLLMError as exc:
                record.setdefault("llm_errors", []).append(str(exc))
                time.sleep(retry_delay * len(record["llm_errors"]))
            except FatalLLMError as exc:
                record.setdefault("llm_errors", []).append(str(exc))
                _stop(state, "llm_unavailable",
                      f"Агент зупинився: модель недоступна ({exc}).")
            except DecisionError as exc:   # невалідний JSON від моделі
                parse_error = exc

        if decision is None and parse_error is None:  # зупинка за лімітом або помилкою API
            record.update(action="stopped", arguments=None, decision_summary="",
                          observation=None, seconds=round(time.perf_counter() - started, 2),
                          llm_calls=state.llm_calls)
            state.trace.append(record)
            if verbose:
                print_step(record)
            break

        try:
            if parse_error is not None:
                raise parse_error
            validate_decision(decision)                     # VALIDATE
            observation = execute_action(decision, state)   # ACT
            record.update(action=decision["action"],
                          arguments=decision["arguments"],
                          decision_summary=decision.get("decision_summary", ""))
        except DecisionError as exc:
            # Помилка стає спостереженням, і модель отримує шанс виправитися
            observation = f"ERROR: {exc}"
            record.update(action="rejected", arguments=None,
                          decision_summary="", rejected=decision)

        record["observation"] = observation
        record["seconds"] = round(time.perf_counter() - started, 2)
        record["llm_calls"] = state.llm_calls
        usage = getattr(decide, "last_usage", None)
        if usage:
            record["usage"] = dict(usage)
        state.trace.append(record)
        if observation is not None:
            state.observations.append(observation)          # UPDATE STATE
        if verbose:
            print_step(record)

    return state

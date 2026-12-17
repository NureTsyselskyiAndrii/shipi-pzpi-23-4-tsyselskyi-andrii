"""Цикл агента ЛР 1, у якому середовищем стала база знань."""

import time
from collections.abc import Callable

from eval.citations import check_citations
from kb.tools import KnowledgeTools

from .errors import DecisionError, FatalLLMError, TransientLLMError
from .reasoning import get_decision
from .state import AgentState
from .validator import validate_decision

# Порівняння трьох тем: 3 пошуки + read_note + finish = 5 кроків; ще 3 - запас
# на переформулювання після NOT_FOUND і виправлення після ERROR (МВ, крок 11).
MAX_STEPS = 8
# Звернення до моделі, зокрема повторні після тимчасових помилок 503/429.
MAX_LLM_CALLS = 10
MAX_OBSERVATION_CHARS = 6000     # довгі спостереження обрізаємо: економія токенів
RETRY_DELAY_S = 5.0

DecideFn = Callable[[str, list[str], int, int], dict]


def execute_action(decision: dict, state: AgentState,
                   tools: KnowledgeTools) -> str | None:
    """Dispatcher: перевірене рішення -> виклик методу бази знань."""
    action, args = decision["action"], decision["arguments"]
    if action == "search_knowledge":
        _reject_repeated_search(args, state)
        state.actions += 1
        return tools.search_knowledge(args["query"], args.get("tag"))
    if action == "read_note":
        state.actions += 1
        return tools.read_note(args["path"])
    if action == "finish":
        _reject_unknown_citations(args["answer"], state)
        state.final_answer = args["answer"]
        state.finished = True
        state.stop_reason = "finish"
        return None
    raise DecisionError(f"no handler for action {action!r}")


def _reject_repeated_search(args: dict, state: AgentState) -> None:
    """Той самий запит дасть ті самі фрагменти: інструкції мало, потрібна перевірка."""
    key = (args["query"].strip().casefold(), (args.get("tag") or "").strip().casefold())
    for record in state.trace:
        if record["action"] != "search_knowledge":
            continue
        old = record["arguments"]
        if key == (old["query"].strip().casefold(),
                   (old.get("tag") or "").strip().casefold()):
            raise DecisionError(
                f"search '{args['query']}' was already done at step {record['step']}; "
                "use its result, change the query or finish")


def _reject_unknown_citations(answer: str, state: AgentState) -> None:
    """Відповідь із посиланням, якого немає у спостереженнях, користувач не побачить."""
    invalid = check_citations(answer, state.observations)["invalid"]
    if invalid:
        raise DecisionError(
            f"citations not found in observations: {invalid}; "
            "copy the source attribute exactly, without path and .md")


def print_step(record: dict) -> None:
    print(f"\nSTEP {record['step']}")
    for error in record.get("llm_errors", []):
        print(f"  LLM ERROR:   {error}")
    print(f"  ACTION:      {record['action']} {record['arguments'] or ''}")
    if record.get("decision_summary"):
        print(f"  DECISION:    {record['decision_summary']}")
    if record["observation"] is not None:
        first = record["observation"].splitlines()[0][:110]
        print(f"  OBSERVATION: {first} ... ({len(record['observation'])} chars)")


def _stop(state: AgentState, reason: str, answer: str) -> None:
    state.finished = True
    state.stop_reason = reason
    state.final_answer = answer


def run_agent(goal: str, tools: KnowledgeTools, decide: DecideFn = get_decision,
              max_steps: int = MAX_STEPS, max_llm_calls: int = MAX_LLM_CALLS,
              retry_delay: float = RETRY_DELAY_S, verbose: bool = True) -> AgentState:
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

        # OBSERVE + REASON: тимчасові помилки API повторюють у межах кроку,
        # кількість спроб обмежена MAX_LLM_CALLS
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
                _stop(state, "llm_unavailable", f"Агент зупинився: модель недоступна ({exc}).")
            except DecisionError as exc:        # невалідний JSON від моделі
                parse_error = exc

        if decision is None and parse_error is None:   # зупинка за лімітом або помилкою API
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
            validate_decision(decision)                            # VALIDATE
            observation = execute_action(decision, state, tools)   # ACT
            record.update(action=decision["action"],
                          arguments=decision["arguments"],
                          decision_summary=decision.get("decision_summary", ""))
        except DecisionError as exc:
            observation = f"ERROR: {exc}"
            record.update(action="rejected", arguments=None,
                          decision_summary="", rejected=decision)

        if observation is not None and len(observation) > MAX_OBSERVATION_CHARS:
            observation = observation[:MAX_OBSERVATION_CHARS] + "\n[...truncated]"
        record["observation"] = observation
        record["seconds"] = round(time.perf_counter() - started, 2)
        record["llm_calls"] = state.llm_calls
        usage = getattr(decide, "last_usage", None)
        if usage:
            record["usage"] = dict(usage)
        state.trace.append(record)
        if observation is not None:
            state.observations.append(observation)                 # UPDATE STATE
        if verbose:
            print_step(record)

    return state

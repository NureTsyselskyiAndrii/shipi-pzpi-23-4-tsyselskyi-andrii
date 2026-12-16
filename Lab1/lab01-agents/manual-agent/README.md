# manual-agent

Мінімальний AI-агент без фреймворку з циклом Observe → Reason → Validate → Act → Update → Evaluate.
Предметна область (варіант 15): ризики OWASP Top 10 для вебзастосунків, **редакція 2025**.

## Склад

| Модуль | Відповідальність |
|--------|------------------|
| `agent/environment.py` | середовище: 10 категорій OWASP Top 10:2025 з джерелами; дії `lookup_owasp_risk`, `suggest_control` |
| `agent/state.py` | `AgentState`: мета, спостереження, трасування, лічильники кроків, викликів LLM і дій |
| `agent/reasoning.py` | спостереження, інструкція, виклик Gemini API, розбір JSON-рішення |
| `agent/validator.py` | білий список дій і перевірка аргументів |
| `agent/loop.py` | диспетчер і цикл з лімітами `MAX_STEPS = 6`, `MAX_LLM_CALLS = 8` |
| `baseline.py` | базова лінія `one_shot_answer()` |
| `main.py` | командний рядок, збереження трасувань у `traces/*.json` |

## Запуск

```bash
cp .env.example .env        # і вписати ключ Gemini API; .env не комітиться
uv sync
uv run python main.py "Порівняй три ризики з найвищими номерами в рейтингу"
uv run python main.py "Порівняй три ризики з найвищими номерами в рейтингу" --mode oneshot
uv run python main.py "Що таке A03 і як від нього захиститися?" --max-steps 4 --tag demo
uv run pytest -q
```

Змінні оточення: `GEMINI_API_KEY` (значення не наводиться), `GEMINI_MODEL` (типово `gemini-3.8-flash`).

## Умови зупинки

- `finish` — модель вважає, що мети досягнуто;
- `max_steps` — вичерпано ліміт ітерацій циклу;
- `max_llm_calls` — вичерпано ліміт звернень до моделі, зокрема повторних після помилок 503 або 429 (поминутний ліміт);
- `llm_unavailable` — критична помилка API: денну квоту вичерпано, ключ недійсний або модель невідома.

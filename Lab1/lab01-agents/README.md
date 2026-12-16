# lab01-agents

Лабораторна робота № 1 з дисципліни «Штучний інтелект у програмній інженерії»: той самий
агент із предметної області OWASP Top 10:2025, побудований двома способами.

| Каталог | Вміст |
|---------|-------|
| `manual-agent/` | власний цикл Observe → Reason → Validate → Act → Update без фреймворку |
| `adk-agent/` | реалізація на Google ADK з тими самими інструментами |
| `experiment/` | оцінки, зведення результатів і прогони, зірвані денною квотою |
| `AGENT-CARD.md` | паспорт агента 1.0.0 |

Трасування всіх запусків: `manual-agent/traces/`, `adk-agent/traces/`. Зведення
будується командою `python3 experiment/summarize.py`.

## Запуск

Потрібні uv і ключ Gemini API. Файл `.env` створюється з `.env.example` і не потрапляє до Git.

```bash
cd manual-agent && uv sync
uv run python main.py "Порівняй три ризики з найвищими номерами в рейтингу"
uv run pytest

cd ../adk-agent && agents-cli install
agents-cli run "Опиши ризик A11 з OWASP Top 10:2025"
agents-cli lint
```

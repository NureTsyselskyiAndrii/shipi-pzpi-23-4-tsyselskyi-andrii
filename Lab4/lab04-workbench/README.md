# lab04-workbench

ЛР 4, варіант 15: робоче місце DevOps-інженера для етапу ЖЦ ПЗ 6 «Розгортання».
Вебзастосунок на Streamlit поєднує базу знань команди (ЛР 2: Obsidian + Chroma)
і команду агентів (ЛР 3: граф ADK 2.x, що готує workflow GitHub Actions).
Артефакт етапу - файл `.github/workflows/ci.yml`.

## Сценарії використання

| № | Сценарій | Кроки користувача | Результат | Метод сервісу |
|---|----------|-------------------|-----------|---------------|
| UC1 | Дізнатися правило команди | Ставить питання в чаті; відкриває нотатку за посиланням | Відповідь з посиланнями `obsidian://` і знайденими фрагментами | `ask` |
| UC2 | Підготувати workflow | Описує, що має робити CI/CD; спостерігає за роботою агентів | Workflow, рецензії безпеки і вартості, рішення DevOps lead, метрики запуску | `run_team` |
| UC3 | Передати workflow в репозиторій | Перевіряє і за потреби редагує YAML; завантажує файл або ZIP | `ci.yml` або ZIP з `.github/workflows/ci.yml` | `check_yaml`, `export_workflow` |
| UC4 | Зберегти погоджений workflow | Вводить ім'я, підтверджує перевірку, зберігає | Нотатка в `Inbox/` сховища | `save_workflow` |
| UC5 | Оцінити результат, стежити за метриками | Ставить оцінку; переглядає історію | Журнал SQLite, середні метрики, CSV | `rate`, `history` |

## Архітектура

```
streamlit_app.py              інтерфейс: 3 вкладки, бічна панель, ліміти
gradio_app.py                 той самий інтерфейс на Gradio (для порівняння)
        │  лише методи сервісу
workbench/service.py          сценарії UC1-UC5
        │
app/agent.py   app/kb_assistant.py   workbench/exporters.py   workbench/storage.py
(граф ЛР 3 +   (агент з пошуком      (ci.yml, ZIP, нотатка     (журнал SQLite)
 retrieve_     у базі знань)          в Inbox)
 context)
        │
kb/ (Chroma, Obsidian)   Gemini API
```

Граф ЛР 3 отримав детермінований вузол `retrieve_context` між `intake` і
`pipeline_writer`: він шукає в базі знань правила команди за текстом запиту і
кладе їх у стан `kb_context`, а інструкція автора workflow містить `{kb_context?}`.

Додаткова функція варіанта - **перевірка YAML перед завантаженням**: YAML,
який повернула команда, можна відредагувати; після кожної зміни застосунок
перевіряє, що YAML розбирається, має ключі `on` і `jobs` і всі дії зафіксовано за
версією. Поки перевірка не пройдена, завантаження і збереження заблоковано.

Після справжніх запусків перевірку доповнено тим, що форма файла не показує:

- значення `permissions` мають бути дійсними (`permissions: none` GitHub не приймає);
- `configure-aws-credentials` з роллю і `deploy-pages` потребують `id-token: write`,
  а `deploy-pages` ще й `environment`;
- SHA коміту, який написала модель, повертається авторові: вона не має доступу до
  GitHub і пише його з пам'яті. Людина може вставити перевірений SHA у редакторі.

Перевірка не запускає workflow і не звертається до GitHub, тому неіснуючого тегу
дії вона не помітить.

## Безпека і людина в циклі

- Ключ лише в `.env` (у `.gitignore`); інтерфейс його не показує.
- `server.address = "localhost"`, `gatherUsageStats = false`.
- Запис у базу знань - лише в `Inbox/`, без перезапису, після позначки,
  імені рецензента і успішної перевірки YAML; сервіс перевіряє це сам.
- Ліміти: 10 запусків команди і 30 питань на сесію.
- Фрагменти нотаток передаються агентам у тегах `<fragment>` як дані.

## Запуск

```bash
cp .env.example .env                 # заповнити; .env не комітиться
uv sync
uv run streamlit run streamlit_app.py            # http://localhost:8501
PYTHONPATH=. uv run streamlit run tests/demo_app.py   # демонстраційний режим без ключа
uv run pytest -q                                  # тести без звернень до API
uv run --group gradio pytest -q                   # разом із тестами Gradio
uv run --group gradio python gradio_app.py        # інтерфейс Gradio, http://localhost:7860
uv run --group gradio python -m tests.demo_gradio # Gradio в демонстраційному режимі
uv run python -m eval.klm                         # розрахунковий час задач за KLM
uv run python -m eval.real_runs                   # справжні запуски з real_requests.json
uv run python -m eval.apply_ratings               # оцінки -> журнал -> eval/runs.csv
uv run python -m eval.sus eval/sus_responses.csv  # SUS після юзабіліті-сесій
uv run python -m eval.sus eval/example_sus_responses.csv  # SUS на ілюстративному прикладі
sqlite3 workbench.db "SELECT kind, created, llm_calls, rating FROM runs"
```

Робочий режим потребує індексу бази знань ЛР 2 (`CHROMA_PATH`). Після збереження
в `Inbox/` переіндексуйте сховище в проєкті ЛР 2: `uv run python -m kb.indexer`.

## Наскрізні тести в браузері

```bash
uv run --group e2e playwright install chromium    # або E2E_CHANNEL=chrome для встановленого Chrome
uv run --group e2e --group gradio pytest e2e
```

Тести самі запускають обидва інтерфейси в демонстраційному режимі. Якщо застосунок уже
працює, його адресу задають змінні `STREAMLIT_URL` і `GRADIO_URL`.

## Справжні запуски

`eval/runs.csv` - експорт журналу: 28 запусків 17.12.2026 з gemini-3.1-flash-lite.
Запити, відповіді і трасування - у `eval/real_requests.json` і `eval/runs/`, оцінки з
поясненнями - у `eval/ratings.csv`.
`eval/usability_protocol.csv` і `eval/sus_responses.csv` порожні: сесій з учасниками ще
не було. Файли `eval/example_*.csv` показують, як їх заповнювати: значення в них
ілюстративні й не є результатами вимірювань. `eval/klm.csv` - розрахунок за моделлю KLM, а не виміри з користувачами.

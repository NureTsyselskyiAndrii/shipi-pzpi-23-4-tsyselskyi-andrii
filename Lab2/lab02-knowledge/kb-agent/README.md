# kb-agent

Агент ЛР 1, у якого середовищем стала база знань: сховище Obsidian (варіант 15,
«Хмара та інфраструктура як код») і його векторний індекс у Chroma.
Дії агента: `search_knowledge`, `read_note`, `finish`; кожне твердження відповіді
підтверджується посиланням `[[Нотатка#Розділ]]`.

## Склад

| Модуль | Відповідальність |
|--------|------------------|
| `kb/config.py` | параметри з `.env`; `make_client` - PersistentClient або HttpClient (`CHROMA_HOST`) |
| `kb/vault.py` | читання нотаток: властивості, теги, вікі-посилання, хеш; `resolve_note_path` з захистом від виходу за межі сховища |
| `kb/chunker.py` | фрагменти за заголовками, довгі розділи - на межах абзаців (`chunk_chars`) |
| `kb/embedder.py` | `GeminiEmbedder` (RETRIEVAL_DOCUMENT / RETRIEVAL_QUERY) і `HashEmbedder` для тестів |
| `kb/store.py` | колекція Chroma: cosine, перевірка моделі ембедингів (`EmbedderMismatch`), фільтр за тегом |
| `kb/indexer.py` | інкрементна індексація за SHA-256 вмісту нотатки |
| `kb/tools.py` | дії агента `search_knowledge` (теги `<fragment>`, `NOT_FOUND` за порогом) і `read_note` |
| `kb/search.py` | налагоджувальний пошук без агента |
| `kb/browse.py` | перегляд записів колекції |
| `kb/lint_vault.py` | перевірка сховища на вимоги ЛР 2 і статистика довжини розділів |
| `eval/eval_retrieval.py` | hit@k, MRR, хибні прийняття, таблиця калібрування порогу |
| `eval/citations.py` | перевірка посилань у відповіді за трасуванням |
| `agent/` | цикл, стан, рішення, валідатор з ЛР 1 з новим простором дій |
| `baseline.py` | one-shot і наївний RAG |
| `main.py` | режими `agent`, `rag`, `oneshot`; результати в `traces/*.json` |
| `experiment/` | трасування експерименту (`final`), два попередні прогони, дослід з ін'єкцією, оцінки і `summarize.py` |

## Захист у циклі агента

Програма, а не інструкція, відхиляє: невідому дію, невідомий тег, повтор того самого
пошуку і фінальну відповідь із посиланням, якого немає у спостереженнях.

## Запуск

```bash
cp .env.example .env               # вписати ключ Gemini API; .env не комітиться
uv sync
uv run python -m kb.lint_vault     # чи відповідає сховище вимогам
uv run python -m kb.indexer        # інкрементна індексація (--rebuild - з нуля)
uv run python -m kb.search "модулі Terraform для середовищ" --tag terraform
uv run python -m eval.eval_retrieval -k 4
uv run python main.py "Як організувати модулі Terraform для dev, staging і prod?"
uv run python main.py "..." --mode rag
uv run python main.py "..." --mode oneshot
uv run python -m eval.citations traces/trace_<час>.json
uv run python -m kb.browse --note Модулі   # записи колекції (chroma browse 1.4.4 не працює з локальною базою)
uv run pytest -q
```

Тести не звертаються до API: ембединги замінює `HashEmbedder`, Chroma працює в
тимчасовому каталозі, рішення моделі задає сценарій. `tests/vault` - фікстура
з прикладу МВ (практики командної розробки), а не база знань варіанта.

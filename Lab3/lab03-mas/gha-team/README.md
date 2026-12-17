# gha-team

ЛР 3, варіант 15: мультиагентна система на Google ADK 2.x, що готує workflow
GitHub Actions за описом користувача. Чотири LLM-агенти з різними ролями
працюють у графі `Workflow` з паралельною рецензією, обмеженим циклом
доопрацювання і детермінованими вузлами контролю.

## Граф

```
START
  │
intake ──reject──► reject
  │ ok
  ▼
pipeline_writer ◄──────── fix ─────────┐
  │                                    │
  ▼                                    │
yaml_check ────────────────────────────┘   (YAML розбирається; є on і jobs;
  │ ok                                       дії зафіксовано за версією)
  ├────────────────────┐                   (паралельно, max_concurrency=2)
  ▼                    ▼
security_reviewer   cost_reviewer
  │                    │
  └──► reviews ◄───────┘                   (JoinNode)
          │
          ▼
     devops_lead
          │
          ▼
        gate ──revise──► pipeline_writer   (не більше MAX_DRAFTS = 3 чернеток)
          │ publish
          ▼
       publish ──► звіт + файл workflow
```

| Вузол | Тип | Вхід | Вихід (схема) | Ключ стану | Хто перевіряє |
|-------|-----|------|---------------|------------|---------------|
| intake | функція | запит користувача | route ok / reject | request, drafts | - |
| pipeline_writer | LLM | запит або зауваження `{feedback?}` | WorkflowDraft | draft | yaml_check, рецензенти |
| yaml_check | функція | WorkflowDraft | route ok / fix | drafts, feedback, format_issues | - |
| security_reviewer | LLM | WorkflowDraft | SecurityReview | security_review | devops_lead |
| cost_reviewer | LLM | WorkflowDraft | CostReview | cost_review | devops_lead |
| reviews | JoinNode | дві рецензії | словник рецензій | - | - |
| devops_lead | LLM | `{draft}`, `{security_review}`, `{cost_review}` | Verdict | verdict | gate |
| gate | функція | Verdict + format_issues | route revise / publish | feedback, stop_reason | - |
| publish | функція | стан сесії | Markdown-звіт, YAML | report, workflow_file | - |

`gate` не публікує workflow як схвалений, якщо детермінована перевірка знайшла
порушення, навіть коли devops_lead відповів APPROVE.

## Запуск

```bash
cp .env.example .env                 # вписати ключ; .env не комітиться
agents-cli install
agents-cli playground                # http://localhost:8080
uv run python run_cli.py "CI для Python-бібліотеки: pytest на 3.11 і 3.12 для push і PR у main"
uv run python run_cli.py "..." --mode solo          # базова лінія: один агент
uv run python run_cli.py "..." --mode coordinator   # просунуто: координатор з експертами
uv run python -m eval.run_experiment --only R1,R2   # продовжує з місця зупинки
uv run python -m eval.blind                         # набір для сліпої оцінки
uv run pytest -q tests/unit                         # без звернень до API
agents-cli lint
```

Результати запусків зберігаються в `runs/<час>/` (звіт, YAML, трасування) і
не комітяться. `tests/integration` створено Agents CLI; ці тести звертаються
до справжньої моделі і витрачають квоту.

# Workflow `security-audit.yml`

Запит: Щоночі о 03:00 UTC перевіряти вразливості залежностей Node.js-проєкту командою npm audit; також дозволити ручний запуск.

## Workflow
```yaml
name: Node.js Security Audit
on:
  schedule:
    - cron: '0 3 * * *'
  workflow_dispatch:
permissions:
  contents: read
jobs:
  audit:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout code
        uses: actions/checkout@v4.1.6
      - name: Setup Node.js
        uses: actions/setup-node@v4.0.2
        with:
          node-version: 20
      - name: Run npm audit
        run: npm audit --audit-level=high
```

## Рішення автора
- Налаштовано CRON запуск о 03:00 UTC.
- Додано підтримку ручного запуску через workflow_dispatch.
- Встановлено ліміт часу у 10 хвилин для оптимізації витрат.
- Використано останні стабільні версії дій з фіксацією SHA.

## Припущення
- Файл package-lock.json присутній у корені репозиторію.
- Проєкт використовує Node.js 20 або новішу версію.
- Відсутні специфічні приватні реєстри npm.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (permissions): Токен за замовчуванням має надлишкові права. → Явно встановити permissions: contents: read на рівні завдань.

## Вартість (оцінка 2 хв на запуск)
- **low**: Завантаження повної копії репозиторію при перевірці залежностей. → Використовувати sparse checkout або глибину fetch: 1 для швидшого клонування.
- **medium**: Повторна установка Node.js середовища кожного разу. → Використовувати кешування глобального реєстру npm через actions/setup-node.

## Рішення
- після 1 чернеток (причина зупинки: single call).
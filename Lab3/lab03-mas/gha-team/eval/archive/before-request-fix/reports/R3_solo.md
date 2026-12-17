# Workflow `security-audit.yml`

Запит: Щоночі о 03:00 UTC перевіряти вразливості залежностей Node.js-проєкту командою npm audit; також дозволити ручний запуск.

## Workflow
```yaml
name: Dependency Security Audit
on:
  schedule:
    - cron: "0 3 * * *"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  audit:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4.1.7
      - name: Setup Node.js
        uses: actions/setup-node@v4.0.2
        with:
          node-version: 20
      - name: Run npm audit
        run: npm audit --audit-level=high
```

## Рішення автора
- Використано schedule для автоматизації щоночі о 03:00 UTC
- Додано workflow_dispatch для можливості ручного запуску
- Встановлено обмеження часу виконання (timeout-minutes) для економії ресурсів
- Мінімальні права доступу (contents: read) забезпечують безпеку

## Припущення
- Проєкт базується на Node.js та містить package-lock.json
- GitHub Actions Runner має доступ до публічного реєстру npm
- Репозиторій не потребує спеціальних прав для виконання audit

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (permissions): Токен за замовчуванням має надлишкові права. → Використовувати явні дозволи, як це зроблено у файлі (permissions: contents: read).

## Вартість (оцінка 2 хв на запуск)
- **low**: Використання ubuntu-latest може бути повільнішим, ніж версія LTS. → Вказати конкретну версію (наприклад, ubuntu-22.04), щоб уникнути затримок при оновленні образів.
- **medium**: Завантаження всіх залежностей під час кожного запуску. → Використовувати кешування (actions/cache) для node_modules, якщо аудит виконується на великих проєктах.

## Рішення
- після 1 чернеток (причина зупинки: single call).
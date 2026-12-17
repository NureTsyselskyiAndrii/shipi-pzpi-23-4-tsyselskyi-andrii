# Workflow `ci.yml`

Запит: CI для Python-бібліотеки: запускати pytest на Python 3.11 і 3.12 для кожного push і pull request у гілку main.

## Workflow
```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    strategy:
      matrix:
        python-version: ['3.11', '3.12']
    steps:
      - name: Checkout code
        uses: actions/checkout@v4.1.7
      - name: Set up Python
        uses: actions/setup-python@v5.1.0
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install pytest
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
      - name: Run tests
        run: pytest
```

## Рішення автора
- Використано матричний підхід для тестування на різних версіях Python одночасно.
- Встановлено обмеження часу виконання (timeout-minutes) для оптимізації витрат.
- Додано мінімальні права доступу (contents: read) для підвищення безпеки.
- Використано конкретні версії (теги) для усіх сторонніх дій.

## Припущення
- Проект є Python-бібліотекою з файлом вимог requirements.txt або стандартною структурою пакету.
- Тести запускаються стандартною командою pytest без спеціальних конфігурацій середовища.
- Репозиторій є публічним або приватним без потреби в додаткових токенах для доступу до приватних залежностей.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (supply_chain): Використання дій за тегом замість SHA-хешів може призвести до зміни коду дії без відома розробника. → Використовувати повний commit SHA для критично важливих робочих процесів для забезпечення незмінності.

## Вартість (оцінка 4 хв на запуск)
- **high**: Повторне встановлення залежностей на кожному кроці споживає зайвий час. → Використати кешування через actions/cache або setup-python з вбудованим кешем pip.
- **medium**: Запуск тестів на кожному пуші може бути надлишковим для дрібних змін. → Використовувати path-filtering для запуску тестів лише при зміні файлів коду або тестів.

## Рішення
- після 1 чернеток (причина зупинки: single call).
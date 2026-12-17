# Workflow `ci.yml`

Запит: CI для Python-бібліотеки: запускати pytest на Python 3.11 і 3.12 для кожного push і pull request у гілку main.

## Workflow
```yaml
name: CI Pipeline on: push: branches: [main] pull_request: branches: [main] permissions: contents: read jobs: test: runs-on: ubuntu-22.04 timeout-minutes: 10 strategy: matrix: python-version: [3.11, 3.12] steps: - name: Checkout code uses: actions/checkout@v4.1.7 - name: Set up Python uses: actions/setup-python@v5.1.0 with: python-version: ${{ matrix.python-version }} - name: Install dependencies run: pip install pytest - name: Run tests run: pytest
```

## Рішення автора
- Використано матрицю для паралельного тестування на обох версіях Python
- Налаштовано тригери виключно для гілки main
- Встановлено обмеження часу виконання (timeout-minutes) для економії ресурсів
- Використано останні стабільні версії дій з фіксацією тегів

## Припущення
- У корені проекту є файл з залежностями або тест автоматично виявляється pytest
- Тести не потребують зовнішніх секретів для виконання
- Проект є Python-бібліотекою стандартної структури

## Детермінована перевірка
- YAML розбирається: ні; jobs: 0; дій зафіксовано: 0 з 0
- явні permissions: ні; timeout-minutes у всіх jobs: ні; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (permissions): Токен GITHUB_TOKEN має стандартні права, які можна звузити → Я вже явно встановив permissions: contents: read, що відповідає мінімальним вимогам

## Вартість (оцінка 4 хв на запуск)
- **high**: Повторне встановлення залежностей на кожному кроці → Використовуйте action/cache для кешування віртуального середовища або залежностей
- **medium**: Використання повних образів ubuntu-latest може бути повільнішим через велику кількість встановленого софту → Перехід на slim-версії або специфічні образи може дещо прискорити запуск

## Рішення
- після 1 чернеток (причина зупинки: single call).

Порушення детермінованої перевірки:
- YAML не розбирається: mapping values are not allowed here
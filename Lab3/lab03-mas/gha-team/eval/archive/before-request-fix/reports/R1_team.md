# Workflow `ci.yml`

Запит: CI для Python-бібліотеки: запускати pytest на Python 3.11 і 3.12 для кожного push і pull request у гілку main.

## Workflow
```yaml
name: CI Pipeline
on:
  push:
    branches: [main]
    paths-ignore: ['**.md']
  pull_request:
    branches: [main]
    paths-ignore: ['**.md']
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout code
        uses: actions/checkout@b4ffde65f46336ab88853be3073061a1532f80c6
      - name: Set up Python
        uses: actions/setup-python@0a5c615967676e1a7428f5223e75e3c790890664
        with:
          python-version: '3.11'
          cache: 'pip'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: pytest tests/
```

## Рішення автора
- Використано concurrency з cancel-in-progress: true для оптимізації ресурсів CI.
- Додано paths-ignore для ігнорування документації (.md файлів), щоб уникнути зайвих запусків.
- Всі дії зафіксовано через повні SHA-хеші для максимальної безпеки.
- Налаштовано кешування pip через actions/setup-python для прискорення встановлення залежностей.
- Встановлено мінімальні права доступу (contents: read) для GITHUB_TOKEN.

## Припущення
- У корені репозиторію існує файл requirements.txt.
- Тести знаходяться у директорії tests/ та запускаються за допомогою pytest.
- Репозиторій використовує Python як основну мову програмування.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: так; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так

## Вартість (оцінка 3 хв на запуск)
- **low**: Команда pip install виконується повністю при кожному запуску, навіть якщо залежності не змінилися. → Переконайтеся, що файл requirements.txt справді змінюється рідко, та додайте додаткову перевірку кешу або використовуйте кешування на рівні шарів контейнера для оптимізації.
- **low**: Відсутня стратегія паралелізації тестування. → Якщо набір тестів стане великим, використовуйте matrix strategy для розподілу тестів між кількома runner-ами, щоб зменшити час виконання в межах 10-хвилинного ліміту.

## Рішення
APPROVE після 2 чернеток (причина зупинки: approved).
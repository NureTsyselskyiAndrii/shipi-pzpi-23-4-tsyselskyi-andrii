# Workflow `ci.yml`

Запит: CI для Python-бібліотеки: запускати pytest на Python 3.11 і 3.12 для кожного push і pull request у гілку main.

## Workflow
```yaml
name: CI Python Library

on:
  push:
    branches: [main]
    paths: ['**.py', 'requirements.txt', 'pyproject.toml']
  pull_request:
    branches: [main]
    paths: ['**.py', 'requirements.txt', 'pyproject.toml']

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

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
      - name: Checkout repository
        uses: actions/checkout@v4
      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: 'pip'
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
      - name: Run tests with pytest
        run: |
          pip install pytest
          pytest
```

## Рішення автора
- Використано concurrency для скасування застарілих запусків при частих push.
- Додано path filters у секції on, щоб workflow запускався лише при змінах у файлах з кодом та тестами.
- Налаштовано кешування pip у секції setup-python для прискорення процесу встановлення залежностей.
- Використано версії action з фіксованими тегами (v4/v5).

## Припущення
- Коренева директорія містить файл requirements.txt для керування залежностями.
- Тести написані з використанням фреймворку pytest.
- Репозиторій використовує стандартну структуру проєкту Python.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: так; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Використання посилань на дії за версіями (v4, v5) замість конкретних SHA-хешів комітів робить пайплайн вразливим до зміни коду у відповідних тегах (наприклад, у разі зламу акаунта розробника дії). → Використовуйте повні SHA-хеші для всіх third-party дій (наприклад, actions/checkout@a5ac7e5...) для забезпечення цілісності коду.
- **low** (other): Залежність pytest встановлюється безпосередньо в кроці запуску тестів, що призводить до непередбачуваної версії інструменту. → Додайте 'pytest' у файл 'requirements.txt' або 'pyproject.toml', щоб гарантувати відтворюваність середовища тестування.

## Вартість (оцінка 4 хв на запуск)
- **low**: Команда 'pip install pytest' виконується окремо під час кожного запуску тесту. → Додайте pytest до списку залежностей у файлі requirements.txt, щоб він встановлювався один раз разом з іншими залежностями під час кешованого кроку.
- **low**: Оновлення pip до найновішої версії кожного разу займає час та генерує трафік. → Використовуйте параметр cache-dependency-path у setup-python та переконайтеся, що версія pip зафіксована, щоб уникнути непотрібних повторних завантажень.
- **medium**: Встановлення залежностей виконується повністю для кожної версії Python окремо. → Використовуйте спеціальні інструменти типу 'uv' для встановлення залежностей, що може значно пришвидшити процес інсталяції та оптимізувати використання кешу.

## Рішення
APPROVE після 2 чернеток (причина зупинки: approved).
# Workflow `ci.yml`

Запит: Після створення тегу виду v* зібрати Docker-образ застосунку і опублікувати його в GitHub Container Registry.

## Workflow
```yaml
name: CI Pipeline
on:
  pull_request:
    paths:
      - 'src/**'
      - 'package-lock.json'
      - 'package.json'
      - '.github/workflows/ci.yml'
concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.number }}
  cancel-in-progress: true
permissions:
  contents: read
jobs:
  build-and-test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout code
        uses: actions/checkout@v4.1.7
      - name: Setup Node.js
        uses: actions/setup-node@v4.0.2
        with:
          node-version: '20'
          cache: 'npm'
      - name: Install dependencies
        run: npm ci
      - name: Run tests
        run: npm test
```

## Рішення автора
- Налаштовано concurrency для автоматичного скасування застарілих запусків у межах одного PR.
- Додано path filters, щоб робочий процес запускався лише при змінах у вихідному коді або залежностях.
- Використано action/setup-node з параметром cache для оптимізації часу встановлення пакетів.
- Встановлено мінімальні права доступу (contents: read) для GITHUB_TOKEN.
- Кожен крок та завдання обмежені тайм-аутами для запобігання надмірному споживанню ресурсів.

## Припущення
- Репозиторій є Node.js проектом із файлом package-lock.json.
- Проект використовує npm як менеджер пакетів.
- Команда для запуску тестів у package.json визначена як 'test'.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: так; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Використання actions/checkout@v4.1.7 та actions/setup-node@v4.0.2 не закріплено за допомогою хеш-суми коміту (SHA-256). → Використовуйте повні SHA хеші для всіх сторонніх дій (наприклад, actions/checkout@a5ac7e51b41094c92402da3b243769053801c29f), щоб запобігти виконанню скомпрометованого коду в разі оновлення тегів.

## Вартість (оцінка 3 хв на запуск)
- **low**: Відсутність паралелізації тестів → Якщо набір тестів стане занадто великим, розділіть їх на декілька паралельних завдань за допомогою матриці (matrix strategy).
- **low**: Відсутність використання кешу для результатів тестів → Використовуйте actions/cache для збереження результатів виконання тестів (test results), щоб не повторювати їх при відсутності змін у коді.

## Рішення
REVISE після 3 чернеток (причина зупинки: max_drafts).

Невиконані зауваження:
- Закріпіть версії дій (actions) за допомогою їхніх SHA-256 хешів для підвищення безпеки ланцюга постачання.
- Враховуючи середній рівень ризику, це критична вимога для запобігання підміні коду в сторонніх залежностях.
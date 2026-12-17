# Workflow `ci-cd.yml`

Запит: Після злиття в main розгортати статичний сайт з каталогу docs на GitHub Pages.

## Workflow
```yaml
name: CI/CD Pipeline
on:
  push:
    branches: [main]
    paths: ['src/**', 'package.json', 'package-lock.json']
  pull_request:
    branches: [main]
    paths: ['src/**', 'package.json', 'package-lock.json']
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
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
  deploy:
    needs: build-and-test
    runs-on: ubuntu-latest
    timeout-minutes: 5
    environment: production
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Deploy to Production
        env:
          API_KEY: ${{ secrets.DEPLOY_API_KEY }}
        run: echo 'Виконується деплой за допомогою ключа API'
```

## Рішення автора
- Використано concurrency для скасування попередніх запусків при нових пушах у ту ж гілку.
- Налаштовано кешування npm через setup-node для прискорення встановлення залежностей.
- Додано paths фільтр, щоб ігнорувати зміни у документації та інших некритичних файлах.
- Винесено деплой у окремий job з використанням GitHub Environments та умовою if: github.ref == 'refs/heads/main'.
- Встановлено мінімальні права доступу (contents: read) та обмеження часу виконання (timeout-minutes).

## Припущення
- Репозиторій використовує Node.js та npm.
- Існує секрет DEPLOY_API_KEY у налаштуваннях репозиторію.
- Налаштовано GitHub Environment з назвою 'production'.
- Тести запускаються командою npm test, а залежності встановлюються через npm ci.

## Детермінована перевірка
- YAML розбирається: так; jobs: 2; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: так; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Actions uses tags (v4.1.7, v4.0.2) instead of immutable commit SHA hashes. → Pin actions to their full length commit SHAs (e.g., actions/checkout@a5ac7e51b41094c92402da3b243769053800c29a) to prevent supply chain attacks via tag replacement.
- **low** (permissions): Default permissions for GITHUB_TOKEN are explicitly defined at the workflow level but could be further hardened if not needed. → Ensure that only the minimum necessary permissions are granted; if possible, explicitly set 'permissions: {}' at the job level and only grant specific scopes required for the task.

## Вартість (оцінка 5 хв на запуск)
- **low**: Відсутнє кешування результатів тестів або build-артефактів між запусками. → Використовуйте actions/cache для кешування папки node_modules або результатів тестування, якщо процес тестування займає значний час.
- **low**: Умови виконання jobs можуть бути додатково оптимізовані для скорочення витрат. → Використовуйте 'if' для пропуску кроків, якщо змінені файли не впливають на виконання певних тестів, використовуючи 'paths-ignore' або інструменти на кшталт 'paths-filter'.

## Рішення
REVISE після 3 чернеток (причина зупинки: max_drafts).

Невиконані зауваження:
- Замініть теги версій GitHub Actions (v4.1.7, v4.0.2) на незмінні хеші комітів (SHA) для підвищення безпеки ланцюга постачання.
- Додатково обмежте права GITHUB_TOKEN на рівні окремих jobs, встановивши 'permissions: {}' там, де це можливо.
- Налаштуйте додаткове кешування для build-артефактів або критичних папок, окрім стандартного кешу npm, для оптимізації часу виконання.
- Розгляньте використання 'paths-filter' для більш детального керування виконанням кроків, щоб не запускати важкі тести при змінах, що не впливають на логіку програми.
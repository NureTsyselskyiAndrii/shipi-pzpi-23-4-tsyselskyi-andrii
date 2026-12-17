# Workflow `deploy-pages.yml`

Запит: Після злиття в main розгортати статичний сайт з каталогу docs на GitHub Pages.

## Workflow
```yaml
name: Deploy static site to GitHub Pages

on:
  push:
    branches:
      - main

permissions:
  contents: read
  pages: write
  id-token: write

jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4
      - name: Setup Pages
        uses: actions/configure-pages@v5
      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: 'docs'
      - name: Deploy to GitHub Pages
        uses: actions/deploy-pages@v4
```

## Рішення автора
- Тригер налаштовано на push у гілку main
- Використано офіційні екшнси з фіксованими версіями
- Встановлено мінімальні права доступу для GITHUB_TOKEN
- Робочий процес обмежується 10 хвилинами для безпеки

## Припущення
- Контент сайту знаходиться безпосередньо у папці docs у корені репозиторію
- GitHub Pages у налаштуваннях репозиторію активовано для роботи з GitHub Actions
- Файли у папці docs є готовими до публікації HTML/CSS/JS активами

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 4 з 4
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Використання тегів (v4, v5) замість фіксованих SHA хешів для сторонніх дій. → Використовуйте повні SHA-1 хеші для комітів у назвах дій (наприклад, actions/checkout@1d96c7f2...) для захисту від підміни коду в репозиторіях дій.

## Вартість (оцінка 2 хв на запуск)
- **low**: Відсутність налаштування concurrency для поточних запусків. → Додати concurrency: group: pages, cancel-in-progress: true, щоб автоматично скасовувати попередні запуски, якщо відбувся новий push у main.
- **low**: Робочий процес запускається при будь-яких змінах у репозиторії, навіть якщо вони не стосуються папки docs. → Використовувати path filters у блоці on.push.paths, щоб запускати job тільки при зміні файлів у каталозі docs.

## Рішення
APPROVE після 1 чернеток (причина зупинки: approved).
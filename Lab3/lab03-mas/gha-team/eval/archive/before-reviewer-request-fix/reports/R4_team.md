# Workflow `deploy-docs.yml`

Запит: Після злиття в main розгортати статичний сайт з каталогу docs на GitHub Pages.

## Workflow
```yaml
name: Deploy Docs to GitHub Pages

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
      - name: Checkout code
        uses: actions/checkout@v4.1.7

      - name: Setup Pages
        uses: actions/configure-pages@v5.0.0

      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3.0.1
        with:
          path: 'docs/'
        timeout-minutes: 5

      - name: Deploy to GitHub Pages
        uses: actions/deploy-pages@d6db90164ac5ed8602b658d57891893d56d56d49
        timeout-minutes: 5
```

## Рішення автора
- Використано тригер push для гілки main.
- Налаштовано мінімальні права доступу для GITHUB_TOKEN.
- Крок розгортання використовує фіксований SHA-хеш для безпеки.
- Встановлено timeout-minutes для завдання та критичних кроків.

## Припущення
- Статичні файли сайту знаходяться у директорії /docs.
- Репозиторій налаштований для використання GitHub Pages через Actions.
- Процес розгортання не потребує додаткових кроків збірки.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 4 з 4
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так

## Вартість (оцінка 2 хв на запуск)
- **low**: Відсутній параметр concurrency для скасування старих запусків при частих push. → Додайте concurrency: group: ${{ github.workflow }}-${{ github.ref }}, cancel-in-progress: true, щоб уникнути черги та зайвих витрат при частих оновленнях.
- **low**: Workflow запускається при будь-яких змінах у репозиторії, навіть якщо вони не стосуються директорії docs. → Використовуйте path filters у розділі push, щоб workflow запускався тільки при змінах у папці docs/.

## Рішення
REVISE після 3 чернеток (причина зупинки: max_drafts).

Невиконані зауваження:
- Додайте параметр concurrency з cancel-in-progress: true, щоб скасовувати застарілі запуски при нових push.
- Налаштуйте path filters у розділі on.push.paths, щоб workflow запускався лише при змінах у папці docs/.
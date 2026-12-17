# Workflow `deploy.yml`

Запит: Після злиття в main розгортати статичний сайт з каталогу docs на GitHub Pages.

## Workflow
```yaml
name: Deploy to GitHub Pages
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
    runs-on: ubuntu-22.04
    timeout-minutes: 5
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - name: Checkout
        uses: actions/checkout@v4.1.7
      - name: Upload Pages artifact
        uses: actions/upload-pages-artifact@v3.0.1
        with:
          path: docs
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4.0.5
```

## Рішення автора
- Використано стандартну процедуру GitHub Pages для розгортання статичних файлів.
- Робочий процес налаштований лише на гілку main для мінімізації витрат.
- Використано принципи найменших привілеїв для токена GITHUB_TOKEN.

## Припущення
- Каталог docs містить вже готовий до публікації HTML/CSS/JS контент.
- GitHub Pages у налаштуваннях репозиторію налаштовано на використання Actions.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 3 з 3
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (permissions): Дозволи id-token необхідні для OIDC, але можуть бути обмежені, якщо не використовуються хмарні провайдери. → Якщо ви не підключаєтеся до AWS/GCP/Azure, видаліть id-token: write.

## Вартість (оцінка 2 хв на запуск)
- **low**: Використання стандартного образу ubuntu-latest може бути повільнішим за специфічну версію. → Вкажіть конкретну версію (наприклад, ubuntu-22.04) для стабілізації часу виконання.
- **low**: Кожен запуск ініціює нову віртуальну машину. → Використовуйте кешування, якщо каталог docs потребує попередньої збірки.

## Рішення
- після 1 чернеток (причина зупинки: single call).
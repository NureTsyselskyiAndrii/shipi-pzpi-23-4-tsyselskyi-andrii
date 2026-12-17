# Workflow `deploy.yml`

Запит: Після злиття в main розгортати статичний сайт з каталогу docs на GitHub Pages.

## Workflow
```yaml
name: Deploy to GitHub Pages on: push: branches: - main permissions: contents: read pages: write id-token: write jobs: build-and-deploy: runs-on: ubuntu-22.04 timeout-minutes: 5 steps: - name: Checkout uses: actions/checkout@v4.1.7 - name: Setup Pages uses: actions/configure-pages@v5.0.0 - name: Upload artifact uses: actions/upload-pages-artifact@v3.0.1 with: path: ./docs - name: Deploy to GitHub Pages uses: actions/deploy-pages@v4.0.5
```

## Рішення автора
- Workflow налаштовано на спрацювання лише при push у гілку main
- Використовуються офіційні GitHub Actions з фіксацією версій
- Розгортання відбувається безпосередньо з локального каталогу docs
- Встановлено timeout-minutes для обмеження часу виконання

## Припущення
- Каталог docs містить статичні файли, готові до публікації
- GitHub Pages активовано для репозиторію
- Проєкт не потребує додаткового етапу збірки (наприклад, npm build)

## Детермінована перевірка
- YAML розбирається: ні; jobs: 0; дій зафіксовано: 0 з 0
- явні permissions: ні; timeout-minutes у всіх jobs: ні; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (permissions): Необхідно підтвердити, що permission pages: write не дає надлишкового доступу. → Це мінімально необхідні права для роботи з GitHub Pages.

## Вартість (оцінка 2 хв на запуск)
- **low**: Кожний запуск витрачає час на ініціалізацію середовища. → Використовуйте кешування, якщо проєкт стане складнішим.

## Рішення
- після 1 чернеток (причина зупинки: single call).

Порушення детермінованої перевірки:
- YAML не розбирається: mapping values are not allowed here
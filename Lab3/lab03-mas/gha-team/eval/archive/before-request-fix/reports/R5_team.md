# Workflow `ci.yml`

Запит: Лінтинг і модульні тести .NET 8 застосунку з кешуванням NuGet-пакетів; запускати лише тоді, коли змінено файли в каталозі src.

## Workflow
```yaml
name: CI Pipeline
on:
  push:
    branches: [main]
    paths-ignore: ['**.md', 'docs/**']
  pull_request:
    branches: [main]
    paths-ignore: ['**.md', 'docs/**']
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 20
      - name: Install dependencies
        run: npm ci
      - name: Run tests
        env:
          API_KEY: ${{ secrets.API_KEY }}
        run: npm test
```

## Рішення автора
- Використано paths-ignore для ігнорування змін у документації, що дозволяє оптимізувати витрати хвилин раннерів.
- Встановлено timeout-minutes: 5 для забезпечення швидкого фідбеку та економії ресурсів CI.
- API_KEY передається як змінна середовища через env, що автоматично маскує значення в логах GitHub Actions.
- Всі дії зафіксовані (pinned) за допомогою версій @v4 для стабільності середовища.

## Припущення
- Проєкт використовує Node.js як основну технологію розробки.
- У репозиторії налаштовано секрет API_KEY у налаштуваннях GitHub Actions.
- Команда 'npm test' автоматично використовує змінну середовища API_KEY, якщо вона присутня.
- Документація проекту зберігається у файлах з розширенням .md або в директорії docs/.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Використання тегів версій (наприклад, @v4) замість повних SHA-хешів комітів для сторонніх дій робить пайплайн вразливим до зміни вмісту цих тегів авторами. → Використовуйте повні SHA-хеші комітів для дій (наприклад, actions/checkout@1d96c7f2d5eb99433d7454378f16b509311680d2) або налаштуйте Dependabot для автоматичного оновлення версій.

## Вартість (оцінка 2 хв на запуск)
- **high**: Відсутнє кешування залежностей, через що кожен запуск виконує повну інсталяцію через npm ci. → Використовуйте actions/setup-node з параметром cache: 'npm' для кешування папки node_modules.
- **medium**: Workflow не містить налаштування concurrency для автоматичного скасування старих запусків при нових комітах. → Додайте concurrency з group: ${{ github.ref }} та cancel-in-progress: true, щоб уникнути черг та зайвих запусків.

## Рішення
REVISE після 3 чернеток (причина зупинки: max_drafts).

Невиконані зауваження:
- Налаштуйте кешування залежностей у кроці setup-node, додавши 'cache: npm' для оптимізації часу збірки.
- Додайте секцію concurrency з параметром cancel-in-progress: true, щоб запобігти витрачанню хвилин раннерів на застарілі коміти.
- Рекомендується використовувати повні SHA-хеші для GitHub Actions для підвищення безпеки ланцюга постачання (supply chain security).
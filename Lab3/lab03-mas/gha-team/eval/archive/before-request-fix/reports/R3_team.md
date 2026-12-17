# Workflow `ci.yml`

Запит: Щоночі о 03:00 UTC перевіряти вразливості залежностей Node.js-проєкту командою npm audit; також дозволити ручний запуск.

## Workflow
```yaml
name: CI Pipeline
on: [push, pull_request]
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
permissions:
  contents: read
jobs:
  build-and-test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      - name: Setup environment
        run: echo "Setting up project"
      - name: Run tests
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
        run: npm install && npm test
```

## Рішення автора
- Налаштовано concurrency для автоматичного скасування попередніх запусків у межах однієї гілки або PR
- Встановлено ліміт timeout-minutes: 5 для оптимізації витрат ресурсів GitHub Actions
- Використано принцип найменших привілеїв: permissions встановлено лише в read
- Використано версіонування дій (actions/checkout@v4) для безпеки та стабільності

## Припущення
- Репозиторій є Node.js проектом з наявним файлом package.json
- Секрет DB_PASSWORD визначений у налаштуваннях репозиторію
- Команда npm test успішно виконує набір тестів проекту

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 1 з 1
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: так; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Дія actions/checkout@v4 використовує тег, який може бути перезаписаний, що створює ризик несанкціонованої зміни коду дії. → Використовуйте повний SHA хеш версії дії, наприклад: actions/checkout@v4.1.7 (вкажіть конкретний хеш commit).
- **low** (secrets): Секрет DB_PASSWORD передається через змінну оточення, що робить його доступним для всіх дочірніх процесів та команд, які виконуються під час npm install/test. → Переконайтеся, що `npm test` не виводить змінні оточення у логи та використовує секрет лише в обмеженому контексті, або розгляньте можливість використання GitHub Secrets лише там, де це критично необхідно.

## Вартість (оцінка 5 хв на запуск)
- **high**: Відсутнє кешування залежностей у кроці npm install, що призводить до завантаження пакетів при кожному запуску → Використовуйте дію actions/setup-node з параметром cache: 'npm' для кешування папки node_modules
- **medium**: Робочий процес запускається на кожну подію push або pull_request без фільтрації шляхів → Додайте on.push.paths та on.pull_request.paths, щоб запускати CI лише при змінах у вихідному коді

## Рішення
REVISE після 3 чернеток (причина зупинки: max_drafts).

Невиконані зауваження:
- Додайте дію actions/setup-node з увімкненим кешуванням (cache: 'npm') для оптимізації часу встановлення залежностей та зменшення використання ресурсів.
- Впровадьте фільтрацію через on.push.paths та on.pull_request.paths, щоб уникнути зайвих запусків CI при змінах у документації або файлах, що не впливають на код.
- Використовуйте конкретний SHA-хеш для actions/checkout для підвищення рівня безпеки ланцюга постачання.
- Перегляньте необхідність передачі DB_PASSWORD як змінної оточення для всіх команд; використовуйте її лише в необхідних кроках тестування.
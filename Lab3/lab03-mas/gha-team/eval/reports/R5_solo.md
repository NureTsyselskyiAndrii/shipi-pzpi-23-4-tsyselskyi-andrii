# Workflow `ci.yml`

Запит: Лінтинг і модульні тести .NET 8 застосунку з кешуванням NuGet-пакетів; запускати лише тоді, коли змінено файли в каталозі src.

## Workflow
```yaml
name: CI Pipeline
on:
  push:
    paths:
      - 'src/**'
    branches: [main]
  pull_request:
    paths:
      - 'src/**'

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-22.04
    timeout-minutes: 10
    steps:
      - name: Checkout
        uses: actions/checkout@v4.1.7
      - name: Setup .NET
        uses: actions/setup-dotnet@v4.0.0
        with:
          dotnet-version: 8.0.x
      - name: Cache NuGet
        uses: actions/cache@v4.0.2
        with:
          path: ~/.nuget/packages
          key: ${{ runner.os }}-nuget-${{ hashFiles('**/packages.lock.json') }}
      - name: Lint
        run: dotnet format --verify-no-changes --folder
      - name: Test
        run: dotnet test --configuration Release --no-restore
```

## Рішення автора
- Використано paths filter для оптимізації запуску CI
- Кешування залежностей через actions/cache для пришвидшення процесу
- Виконання лінтингу та тестів у межах одного Job для мінімізації витрат часу на ініціалізацію
- Встановлено таймаут 10 хвилин для запобігання завислим процесам

## Припущення
- Проєкт використовує стандартну структуру .NET CLI
- Наявний файл packages.lock.json для коректного кешування NuGet
- Використовується офіційний образ ubuntu-22.04

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 3 з 3
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (supply_chain): Використання дій без SHA-хешування (тільки теги) → Використовуйте повні SHA-хеші для забезпечення незмінності коду дій.

## Вартість (оцінка 5 хв на запуск)
- **high**: Завантаження нових пакетів при кожному запуску, якщо кеш не збігається → Використовувати lock-файли для стабільності ключів кешу та мінімізації пропущених кешів.
- **medium**: Запуск лінтера та тестів в одній послідовності → Використовувати паралельні jobs для лінтингу та тестів, якщо проєкт значно зросте в розмірах.

## Рішення
- після 1 чернеток (причина зупинки: single call).
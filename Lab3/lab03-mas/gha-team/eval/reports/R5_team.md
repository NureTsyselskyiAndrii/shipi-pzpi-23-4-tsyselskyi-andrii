# Workflow `dotnet-ci.yml`

Запит: Лінтинг і модульні тести .NET 8 застосунку з кешуванням NuGet-пакетів; запускати лише тоді, коли змінено файли в каталозі src.

## Workflow
```yaml
name: .NET CI

on:
  push:
    paths:
      - 'src/**'
  pull_request:
    paths:
      - 'src/**'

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
        uses: actions/checkout@v4

      - name: Setup .NET 8
        uses: actions/setup-dotnet@v4
        with:
          dotnet-version: '8.0.x'
          cache: true

      - name: Restore dependencies
        run: dotnet restore src/App.sln

      - name: Lint (Format check)
        run: dotnet format src/App.sln --verify-no-changes --verbosity normal

      - name: Run unit tests
        run: dotnet test src/App.sln --no-restore --configuration Release
```

## Рішення автора
- Використано concurrency для автоматичного скасування попередніх збірок у межах однієї гілки.
- Налаштовано тригери на основі шляхів (paths) для виконання лише при змінах у каталозі src.
- Використано вбудований параметр cache: true у кроці setup-dotnet для автоматизації кешування NuGet-пакетів.
- Встановлено ліміт часу виконання (timeout-minutes) для оптимізації використання ресурсів.

## Припущення
- У кореневому каталозі src існує файл розв'язку App.sln.
- Проєкт використовує .NET 8 SDK.
- Команда dotnet format налаштована для перевірки стилю коду в проєкті.
- Unit-тести доступні через команду dotnet test.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 2 з 2
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: так; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Використання дій без фіксації версій (pinning) за хешем SHA, що залишає ризик виконання скомпрометованого коду при оновленні тегів. → Використовуйте версії з хешем commit SHA, наприклад: actions/checkout@a5ac7e51b41094c92402da3b243769053800c29a замість actions/checkout@v4.

## Вартість (оцінка 5 хв на запуск)
- **medium**: Команда dotnet restore виконується окремо після setup-dotnet, хоча кешування вже активовано. → Видаліть окремий крок dotnet restore, оскільки команда dotnet test автоматично викликає restore, а кешування вже підключено через параметри setup-dotnet.
- **low**: Збірка та тестування виконуються в одному великому кроці, що ускладнює діагностику та час виконання. → Використовуйте прапорець --no-build у кроці dotnet test, якщо крок dotnet build виконується окремо, щоб уникнути повторної компіляції коду.
- **low**: За замовчуванням використовуються ресурси, які можуть бути надлишковими для швидких тестів. → Використовуйте змінну середовища DOTNET_NOLOGO та DOTNET_CLI_TELEMETRY_OPTOUT, щоб зменшити накладні витрати часу на логування та збір телеметрії.

## Рішення
APPROVE після 2 чернеток (причина зупинки: approved).
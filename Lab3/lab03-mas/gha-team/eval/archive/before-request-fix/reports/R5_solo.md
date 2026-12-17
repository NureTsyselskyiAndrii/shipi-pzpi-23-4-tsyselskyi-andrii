# Workflow `dotnet-ci.yml`

Запит: Лінтинг і модульні тести .NET 8 застосунку з кешуванням NuGet-пакетів; запускати лише тоді, коли змінено файли в каталозі src.

## Workflow
```yaml
name: .NET CI
on:
  push:
    paths: ['src/**']
  pull_request:
    paths: ['src/**']
permissions:
  contents: read
jobs:
  build-and-test:
    runs-on: ubuntu-22.04
    timeout-minutes: 10
    steps:
      - name: Checkout code
        uses: actions/checkout@b4ffde65f46336ab88853be3078a63a038f8364c
      - name: Setup .NET
        uses: actions/setup-dotnet@4d6c8fcf3c861d54580327f32994c96576882250
        with:
          dotnet-version: 8.0.x
      - name: Restore dependencies
        uses: actions/cache@13aa2343c6c98695f87747e43372c0ca582103f5
        with:
          path: ~/.nuget/packages
          key: ${{ runner.os }}-nuget-${{ hashFiles('**/packages.lock.json') }}
      - name: Lint
        run: dotnet format --verify-no-changes
      - name: Test
        run: dotnet test --no-restore --configuration Release
```

## Рішення автора
- Використано paths filter для оптимізації запуску лише при змінах у src/
- Використано кешування NuGet пакетів через actions/cache
- Впроваджено least-privilege permission (тільки read)
- Всі дії закріплені за конкретними комітами для безпеки

## Припущення
- Репозиторій містить файли проектів .NET у підкаталогах src/
- Використовується lock-файл для стабільного кешування пакетів
- Розмір проекту не перевищує ліміти кешу GitHub Actions

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 3 з 3
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: так

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (supply_chain): Використання дій сторонніх розробників → Періодично оновлювати хеш-теги (SHA) дій для отримання виправлень безпеки.

## Вартість (оцінка 5 хв на запуск)
- **high**: Завантаження пакетів з нуля при кожному запуску → Використовувати стабільний ключ для кешу та налаштувати робочий процес так, щоб кеш оновлювався рідше.
- **medium**: Відсутність паралелізації тестів → Якщо проект великий, розділити тести на кілька паралельних джобів.

## Рішення
- після 1 чернеток (причина зупинки: single call).
# Workflow `publish.yml`

Запит: Після створення тегу виду v* зібрати Docker-образ застосунку і опублікувати його в GitHub Container Registry.

## Workflow
```yaml
name: Build and Push Image
on:
  push:
    tags:
      - 'v*'
permissions:
  contents: read
  packages: write
jobs:
  build-and-push:
    runs-on: ubuntu-22.04
    timeout-minutes: 10
    steps:
      - name: Checkout
        uses: actions/checkout@v4.1.7
      - name: Login to GitHub Container Registry
        uses: docker/login-action@v3.3.0
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - name: Build and push
        uses: docker/build-push-action@v6.5.0
        with:
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.ref_name }}
```

## Рішення автора
- Workflow запускається автоматично лише при створенні Git-тегів, що починаються на 'v'.
- Використано офіційні Docker-дії, закріплені за конкретними версіями для безпеки.
- Для автентифікації використовується вбудований GITHUB_TOKEN з мінімально необхідними правами.
- Додано ліміт часу виконання (timeout-minutes) для оптимізації використання ресурсів.

## Припущення
- У репозиторії наявний Dockerfile у кореневій директорії.
- У користувача/організації є права на запис у GitHub Container Registry (GHCR).
- Репозиторій є публічним або налаштований так, що GITHUB_TOKEN має права на запис пакетів.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 3 з 3
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (permissions): Надано доступ packages: write, що дає право змінювати пакети. → Це необхідно для публікації, але варто налаштувати захист пакетів у GitHub, щоб заборонити видалення версій.

## Вартість (оцінка 5 хв на запуск)
- **high**: Кожен запуск збирає образ з нуля, завантажуючи всі залежності. → Використовуйте кешування шарів Docker (docker/build-push-action cache-from/cache-to), щоб пришвидшити повторні збірки.
- **medium**: Використання стандартного раннера може бути повільним для великих застосунків. → Якщо збірка триває довго, розгляньте можливість використання self-hosted раннерів з кращим CPU/RAM.

## Рішення
- після 1 чернеток (причина зупинки: single call).
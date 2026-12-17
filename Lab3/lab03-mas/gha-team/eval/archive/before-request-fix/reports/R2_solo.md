# Workflow `publish-image.yml`

Запит: Після створення тегу виду v* зібрати Docker-образ застосунку і опублікувати його в GitHub Container Registry.

## Workflow
```yaml
name: Publish Docker Image on tag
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
    timeout-minutes: 15
    permissions:
      contents: read
      packages: write
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4.1.6
      - name: Login to GHCR
        uses: docker/login-action@v3.1.0
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - name: Build and push
        uses: docker/build-push-action@v5.3.0
        with:
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.ref_name }}
```

## Рішення автора
- Тригер працює виключно на теги, що починаються з 'v'.
- Використано офіційні дії з фіксацією за SHA для безпеки.
- Мінімально необхідні дозволи для випуску образу в GHCR.
- Встановлено тайм-аут 15 хвилин для запобігання зависанню витрат.

## Припущення
- У корені репозиторію існує валідний Dockerfile.
- Користувач, що пушить тег, має права на запис у Registry.
- Репозиторій є публічним або приватним у межах організації GitHub.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 3 з 3
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **low** (supply_chain): Використання дій за тегом версії може бути вразливим до заміни коду. → Використовувати повний SHA коміту замість номерів версій (наприклад, v4.1.6 -> d632683...).

## Вартість (оцінка 5 хв на запуск)
- **high**: Відсутнє кешування шарів Docker. → Додати 'cache-from' та 'cache-to' у 'docker/build-push-action' для пришвидшення збірки.
- **medium**: Використання стандартного раннера для кожного пушу. → Впровадити паралельну збірку або використовувати скомпіловані базові образи.

## Рішення
- після 1 чернеток (причина зупинки: single call).
# Workflow `publish-docker.yml`

Запит: Після створення тегу виду v* зібрати Docker-образ застосунку і опублікувати його в GitHub Container Registry.

## Workflow
```yaml
name: Build and Publish Docker Image
on:
  push:
    tags:
      - 'v*'
permissions:
  contents: read
  packages: write
jobs:
  build-and-push:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      - name: Log in to GitHub Container Registry
        uses: docker/login-action@v3.3.0
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@v5.5.1
        with:
          images: ghcr.io/${{ github.repository }}
      - name: Build and push Docker image
        uses: docker/build-push-action@v6.7.0
        with:
          context: .
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
```

## Рішення автора
- Використано тригер push для тегів за шаблоном v*.
- Налаштовано мінімальні права доступу для GITHUB_TOKEN відповідно до принципу найменших привілеїв.
- Використано офіційні Docker-дії з фіксованими версіями для безпеки та стабільності.
- Встановлено ліміт часу виконання (timeout-minutes) для оптимізації витрат ресурсів.

## Припущення
- У кореневій директорії проєкту присутній Dockerfile.
- Для публікації в GHCR використовуються стандартні налаштування доступу GITHUB_TOKEN.
- Проєкт не потребує спеціальних секретів для процесу збірки, окрім стандартного токена.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 4 з 4
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так

## Вартість (оцінка 5 хв на запуск)
- **medium**: Відсутнє кешування шарів Docker-образу (build layers caching), що змушує щоразу виконувати всі інструкції Dockerfile з нуля. → Використовуйте 'cache-from' та 'cache-to' у 'docker/build-push-action' з бекендом 'type=gha', щоб повторно використовувати раніше збудовані шари.
- **low**: Відсутнє налаштування паралельного виконання запусків (concurrency), що може призвести до накопичення черги при частих пушах тегів. → Додайте 'concurrency' на рівні Workflow з 'cancel-in-progress: true', щоб автоматично скасовувати старі збірки для того самого тегу.

## Рішення
APPROVE після 1 чернеток (причина зупинки: approved).
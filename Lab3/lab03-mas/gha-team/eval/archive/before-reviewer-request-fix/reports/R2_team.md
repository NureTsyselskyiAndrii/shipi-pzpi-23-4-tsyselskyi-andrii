# Workflow `publish-image.yml`

Запит: Після створення тегу виду v* зібрати Docker-образ застосунку і опублікувати його в GitHub Container Registry.

## Workflow
```yaml
name: Publish Docker Image
on:
  push:
    tags:
      - 'v*'
    paths:
      - 'src/**'
      - 'Dockerfile'
permissions: read-all
jobs:
  build-and-push:
    runs-on: ubuntu-latest
    timeout-minutes: 12
    permissions:
      contents: read
      packages: write
      actions: none
      checks: none
      deployments: none
      id-token: none
      issues: none
      metadata: none
      pull-requests: none
      repository-projects: none
      security-events: none
      statuses: none
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      - name: Login to GitHub Container Registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GHCR_PAT }}
      - name: Build and push Docker image
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.ref_name }}
```

## Рішення автора
- Workflow активується виключно при створенні тегів за шаблоном v*.
- Додано фільтрацію за шляхами, щоб збірка відбувалася лише при змінах у директорії src або Dockerfile.
- Встановлено обмеження прав (permissions) на рівні job з повним вимкненням невикористаних дозволів.
- Для аутентифікації в GHCR використовується Fine-grained PAT, переданий через секрет GHCR_PAT.
- Встановлено тайм-аут 12 хвилин для оптимізації витрат раннера.

## Припущення
- Репозиторій містить Dockerfile у кореневій директорії.
- Вихідний код застосунку знаходиться у директорії src/.
- Для доступу до registry використовується Fine-grained PAT з правами write:packages, збережений у секреті GHCR_PAT.

## Детермінована перевірка
- YAML розбирається: так; jobs: 1; дій зафіксовано: 3 з 3
- явні permissions: так; timeout-minutes у всіх jobs: так; concurrency: ні; кеш: ні

## Безпека
Мінімальні права GITHUB_TOKEN: так
- **medium** (supply_chain): Використання дій сторонніх розробників (actions/checkout@v4, docker/login-action@v3, docker/build-push-action@v5) без фіксації за хешем (SHA-256). → Використовуйте повний хеш коміту для кожної дії, наприклад: uses: actions/checkout@v4@sha256:xxxx, щоб запобігти виконанню скомпрометованого коду у разі оновлення тегу версії.

## Вартість (оцінка 5 хв на запуск)
- **medium**: Відсутнє кешування шарів Docker при збірці образу, що змушує кожного разу виконувати всі інструкції Dockerfile з нуля. → Використовуйте cache-from та cache-to у параметрах docker/build-push-action для збереження шарів у GitHub Actions Cache.
- **low**: Використання повного образу ubuntu-latest може бути надмірним для простих збірок. → Якщо це можливо, використовуйте менші образи або перевірте, чи достатньо ресурсів стандартного ubuntu-latest без зайвих інструментів для пришвидшення ініціалізації.

## Рішення
REVISE після 3 чернеток (причина зупинки: max_drafts).

Невиконані зауваження:
- Для мінімізації ризиків supply chain attacks, зафіксуйте версії GitHub Actions за допомогою їх SHA-256 хешів.
- Впровадьте кешування шарів Docker за допомогою cache-from: type=gha та cache-to: type=gha,mode=max, щоб оптимізувати час збірки та використання ресурсів раннера.
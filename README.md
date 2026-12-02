# IT Asset Manager

Внутренняя self-hosted система учёта ИТ-активов. M0 предоставляет начальную схему PostgreSQL, health API и русскоязычную страницу состояния. Прогресс и результаты проверок указаны в [статусе проекта](docs/STATUS.md) и [плане M0](docs/plans/M0-foundation.md).

## Запуск в Docker на Windows и Linux

Нужны Git, Docker Engine с Linux-контейнерами и плагин Compose v2 или новее. На Windows подходит Docker Desktop. Скопируйте шаблон в корне проекта.

```powershell
Copy-Item .env.example .env
```

```bash
cp .env.example .env
```

Заполните `POSTGRES_PASSWORD` случайным паролем и `DJANGO_SECRET_KEY` случайной строкой длиной от 50 символов. Для генерации каждого значения можно использовать `python -c "import secrets; print(secrets.token_hex(32))"`. Оставьте `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1` для локального запуска. Не сохраняйте заполненный `.env` в Git.

```sh
docker compose config --quiet
docker compose up --build --wait --wait-timeout 120
docker compose ps --all
docker compose logs migrate
```

Откройте [страницу состояния](http://127.0.0.1:8080/). Nginx доступен на `127.0.0.1:8080`. Порт можно изменить через `WEB_PORT`. Backend и PostgreSQL доступны внутри сети Compose. `migrate` завершает работу с кодом 0 после применения миграций, затем запускаются Gunicorn и Nginx.

```sh
curl http://127.0.0.1:8080/api/v1/health/live
curl http://127.0.0.1:8080/api/v1/health/ready
docker compose down
```

В Windows PowerShell при необходимости используйте `curl.exe`. Команда `down` сохраняет именованный том `db-data`.

## Нативная разработка

Нужны Python 3.13, uv 0.13.12, Node.js 24 LTS и pnpm 12.25.1. Версию pnpm читает Corepack из `frontend/package.json`. Вместо Corepack можно установить `npm install --global pnpm@12.25.1` и вызывать `pnpm` напрямую. На Windows uv можно установить командой `py -3.13 -m pip install --user uv==0.13.12` и вызывать через `py -3.13 -m uv`, если `uv` отсутствует в PATH.

Поднимите PostgreSQL с локальным портом. Для другого порта задайте одинаковые значения `DEV_DB_PORT` и `POSTGRES_PORT` в `.env`.

```sh
docker compose -f compose.yaml -f compose.dev-db.yaml up --wait db
```

Из каталога `backend/` выполните команды в первом терминале.

```sh
uv sync --locked
uv run --frozen --env-file ../.env python manage.py migrate --noinput
uv run --frozen --env-file ../.env python manage.py runserver 127.0.0.1:8000
```

Из каталога `frontend/` выполните команды во втором терминале.

```sh
corepack pnpm install --frozen-lockfile
corepack pnpm dev
```

Откройте [Vite](http://127.0.0.1:5173/). Запросы к `/api` идут через прокси Vite на Django `127.0.0.1:8000`. После остановки обоих процессов PostgreSQL можно остановить командой `docker compose -f compose.yaml -f compose.dev-db.yaml down`.

## API и проверки

| Метод и путь | Результат |
|---|---|
| `GET /api/v1/health/live` | `200 {"status":"live"}`, без запроса к БД |
| `GET /api/v1/health/ready` | `200 {"status":"ready"}` после запроса к БД, `503 {"status":"unavailable"}` при отказе подключения |
| `GET /api/v1/schema` | Публичная схема OpenAPI в JSON |
| Неизвестный путь API | `404 {"detail":"Not found."}` |

Из `backend/`. Для миграций и pytest используйте выделенный локальный PostgreSQL и роль с правом создавать тестовую БД.

```sh
uv run --frozen ruff check --config pyproject.toml . ../scripts
uv run --frozen ruff format --check --config pyproject.toml . ../scripts
uv run --frozen mypy
uv run --frozen python manage.py check
uv run --frozen --env-file ../.env python manage.py makemigrations --check --dry-run
uv run --frozen --env-file ../.env python manage.py migrate --check
uv run --frozen --env-file ../.env pytest
```

Из `frontend/`.

```sh
corepack pnpm lint
corepack pnpm format:check
corepack pnpm typecheck
corepack pnpm test
corepack pnpm build
```

Из корня после установки обоих наборов зависимостей. Команда с `--write` обновляет [OpenAPI](openapi.yaml) и [типы клиента](frontend/src/api/schema.d.ts). Команда без аргумента проверяет дрейф обоих файлов.

```sh
uv run --project backend --frozen python scripts/contract.py --write
uv run --project backend --frozen python scripts/contract.py
```

Интеграционный [smoke](scripts/smoke.py) временно останавливает PostgreSQL и затем запускает его снова. Запускайте его на выделенном проекте Compose с отдельным env-файлом и свободным портом. При необходимости измените `WEB_PORT` в env-файле и URL в проверке.

```sh
docker compose --env-file .env.smoke -p itam-m0-smoke up --build --wait --wait-timeout 120
python scripts/smoke.py --env-file .env.smoke --project itam-m0-smoke --url http://127.0.0.1:8080
docker compose --env-file .env.smoke -p itam-m0-smoke down
```

## Production-shaped конфигурация

`docker compose --env-file .env -f compose.yaml config --quiet` проверяет базовую конфигурацию без локального override. В этом режиме Django включает redirect на HTTPS для API, Secure cookies и HSTS для хоста. Nginx публикуется на loopback. Перед ним нужен доверенный TLS-терминатор, который перенаправляет HTTP на HTTPS, сохраняет `Host` и сам устанавливает `X-Forwarded-Proto`. Укажите точные имена хостов в `DJANGO_ALLOWED_HOSTS`. Параметры `DJANGO_HSTS_INCLUDE_SUBDOMAINS` и `DJANGO_HSTS_PRELOAD` включаются после подтверждения области домена. TLS и отдельные роли БД входят в подготовку пилота по [плану доставки](docs/DELIVERY.md).

Первичный запуск на пустом томе создаёт таблицы Django и `accounts_user`. Повторный запуск миграций проверяет историю и применяет только новые миграции. Перед обновлением используемой БД снимите резервную копию. При откате приложения сохраните том и проверьте совместимость схемы с предыдущей версией. Для несовместимых изменений используйте согласованное восстановление или исправление следующей миграцией.

## Проектные документы

- [Архитектура](docs/ARCHITECTURE.md) и [ADR](docs/adr/)
- [Продукт](docs/PRODUCT.md), [модель учёта](docs/DOMAIN.md), [UI](docs/UI.md) и [безопасность](docs/SECURITY.md)
- [Дорожная карта](docs/ROADMAP.md), [решения владельца](docs/DECISIONS.md) и [доставка](docs/DELIVERY.md)

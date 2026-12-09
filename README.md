# IT Asset Manager

Внутренняя self-hosted система учёта ИТ-активов. На M1 доступны рабочие пространства организаций, сессионный вход, управление доступом, справочники сотрудников и подразделений и аудит. Прогресс и результаты проверок указаны в [статусе проекта](docs/STATUS.md) и [плане M0](docs/plans/M0-foundation.md).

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

## Учётные записи и демонстрационные данные

После запуска создайте платформенного администратора и отдельную локальную учётную запись для первого администратора новой организации. Команда запрашивает пароль в терминале. Для автоматизации команд доступен `--password-stdin`. Передавайте значение из доверенного источника через stdin.

```sh
docker compose exec backend python manage.py bootstrap_platform_admin demo-owner
docker compose exec backend python manage.py create_local_user demo-operator
```

В локальном тестовом стеке при необходимости подготовьте три демонстрационные организации и синтетических сотрудников. Повторный запуск сохраняет существующие записи, роли и архивное состояние.

```sh
docker compose exec -e AIETS_ALLOW_DEMO_DATA=1 backend python manage.py seed_demo --admin-username demo-owner
```

Войдите на главной странице. Через «Управление организациями» платформенный администратор может создать ещё одну организацию и назначить существующего локального пользователя первым администратором. Через переключатель доступны пространства с активным членством. Состояние сервиса доступно на `/status`. Для нативной среды те же management-команды выполняются из `backend/` через `uv run --env-file ../.env python manage.py`.

## Каталог и места хранения

В рабочем пространстве выберите «Места хранения» для дерева и таблицы мест или «Каталог» для моделей, категорий, типов и производителей. Org admin и Operator создают, редактируют и архивируют записи. Viewer и Auditor читают карточки и таблицы.

API каталога доступен через `/api/v1/organizations/{org_id}/` с путями `locations`, `categories`, `item-types`, `manufacturers` и `item-models`. Коллекции поддерживают `GET` и `POST`, карточки `GET` и `PATCH`, архивация выполняется через `POST /{entry_id}/archive`. Лимит страницы по умолчанию 25, максимальный 100. Используйте `roots=true` или `parent=<uuid>` для навигации по дереву. Допустимые параметры поиска, фильтров, сортировок и схемы запросов описаны в [OpenAPI](openapi.yaml).


## API и проверки

| Метод и путь | Результат |
|---|---|
| `GET /api/v1/health/live` | `200 {"status":"live"}`, без запроса к БД |
| `GET /api/v1/health/ready` | `200 {"status":"ready"}` после запроса к БД, `503 {"status":"unavailable"}` при отказе подключения |
| `GET /api/v1/schema` | Публичная схема OpenAPI в JSON |
| Неизвестный путь API | `404 {"detail":"Not found."}` |
| `/api/v1/auth/{csrf,login,logout,me}` | Сессионный вход, профиль и выход |
| `/api/v1/organizations/{org_id}/…` | Справочники, членство и аудит с проверкой доступа |
| `/api/v1/platform/organizations` | Отдельная поверхность системного управления организациями |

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

## Инструменты управления и проверки

```sh
python scripts/project.py doctor
python scripts/project.py start --build
python scripts/project.py status
python scripts/project.py smoke
python scripts/project.py verify --quick
python scripts/project.py logs --tail 50 backend web
python scripts/project.py restart
python scripts/project.py stop
```

Команды запуска используют `.env` в корне. Можно передать `--env-file` и `--project`. `status` выводит исходный SHA и метки запущенных образов. Метка `unknown` означает, что образ собран без метаданных исходников. `--build` явно пересобирает образы, `stop` и `restart` сохраняют PostgreSQL. `smoke --url http://127.0.0.1:8080` проверяет уже работающий экземпляр запросами чтения.

Windows-обёртки в [tools/windows](tools/windows/) можно запускать двойным щелчком, из CMD, PowerShell и терминала VS Code. Они принимают те же аргументы, возвращают код Python и завершаются без паузы. В терминале используйте `tools\windows\03-status.bat --help` для примера справки. Для нативного Python 3.13 в Windows также подходит `py -3.13 scripts/project.py`.

Полная проверка — `python scripts/project.py verify --full`. Она создаёт отдельный Compose-проект, PostgreSQL и том. Отдельные группы доступны через `test --group`, включая `e2e`; совместное использование с рабочим стеком описано в [TESTING.md](docs/TESTING.md).

## Production-shaped конфигурация

`docker compose --env-file .env -f compose.yaml config --quiet` проверяет базовую конфигурацию без локального override. В этом режиме Django включает redirect на HTTPS для API, Secure cookies и HSTS для хоста. Nginx публикуется на loopback. Перед ним нужен доверенный TLS-терминатор, который перенаправляет HTTP на HTTPS, сохраняет `Host` и сам устанавливает `X-Forwarded-Proto`. Укажите точные имена хостов в `DJANGO_ALLOWED_HOSTS`. Параметры `DJANGO_HSTS_INCLUDE_SUBDOMAINS` и `DJANGO_HSTS_PRELOAD` включаются после подтверждения области домена. TLS и отдельные роли БД входят в подготовку пилота по [плану доставки](docs/DELIVERY.md).

Первичный запуск на пустом томе создаёт таблицы Django и `accounts_user`. Повторный запуск миграций проверяет историю и применяет только новые миграции. Перед обновлением используемой БД снимите резервную копию. При откате приложения сохраните том и проверьте совместимость схемы с предыдущей версией. Для несовместимых изменений используйте согласованное восстановление или исправление следующей миграцией.

## Проектные документы

- [Архитектура](docs/ARCHITECTURE.md) и [ADR](docs/adr/)
- [Продукт](docs/PRODUCT.md), [модель учёта](docs/DOMAIN.md), [UI](docs/UI.md) и [безопасность](docs/SECURITY.md)
- [Дорожная карта](docs/ROADMAP.md), [решения владельца](docs/DECISIONS.md), [доставка и приёмка](docs/DELIVERY.md), [проверки](docs/TESTING.md)

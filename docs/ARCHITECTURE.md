# Архитектура и технологический стек

Статус: предлагаемая архитектура; принять ADR на M0. Один репозиторий, модульный монолит, REST API, реляционная БД. Не создавать распределённую систему до измеренной необходимости.

## Выбор технологий

| Слой | Предлагаемый стек | Причина |
|---|---|---|
| Backend | Python 3.13, Django 5.2 LTS, Django REST Framework | ORM, миграции, auth, админка для служебных справочников, транзакции |
| API contract | drf-spectacular, OpenAPI 3, openapi-typescript | Документированный и типизированный API |
| Database | PostgreSQL 17 | FK, CHECK, partial unique, row locks, ACID, JSONB для гибких атрибутов |
| Frontend | Node 24 LTS, React, TypeScript, Vite | SPA внутреннего сервиса, нет требования SEO/SSR |
| UI | MUI + TanStack Query + TanStack Table, React Router | Готовые доступные компоненты, запросы, таблицы и маршрутизация |
| Формы | React Hook Form + Zod | Удобство и ранняя валидация; backend остаётся authoritative |
| Dependencies | uv (pyproject.toml + uv.lock), pnpm (pnpm-lock.yaml) | Повторяемые установки |
| Quality | Ruff, mypy + django-stubs, pytest/pytest-django; ESLint, Prettier, tsc, Vitest/Testing Library, Playwright | Проверки кода, интеграции и E2E |
| Runtime | Docker Compose v2, Gunicorn, Nginx | Простая установка на Linux VM, один origin |
| Files | Private persistent volume + Django storage interface | Простое self-hosted начало; S3-compatible адаптер позже |
| CI/CD | GitHub Actions + GHCR (если доступен корпоративный GitHub) | PR checks, сборка и публикация immutable images |

Версии точных пакетов и Docker base images установить после проверки официальных матриц совместимости и успешной сборки M0, закрепить в lock-файлах. Не использовать `latest`, prerelease или неподдерживаемые версии. Django 5.2 LTS поддерживается до апреля 2028, PostgreSQL 17 — до ноября 2029 по политикам на дату исследования. Python 3.13 выбран консервативно; DRF совместимость проверить. Не вводить UI библиотеки без ясного применения; тяжёлые платные компоненты не требуются. Альтернатива — NestJS + Prisma + React, но Python/Django сокращает работу над типовыми административными функциями; выбор не навязан существующим проектом.

Ссылки: https://www.djangoproject.com/download/ ; https://www.django-rest-framework.org/ ; https://www.postgresql.org/support/versioning/ ; https://nodejs.org/en/about/previous-releases ; https://docs.docker.com/compose/how-tos/startup-order/ .

## Топология

```mermaid
flowchart LR
  U[Browser] -->|HTTPS| N[Nginx: SPA and API proxy]
  N --> F[React static build]
  N -->|/api/v1| A[Django + DRF + Gunicorn]
  A --> P[(PostgreSQL)]
  A --> S[(Private media volume)]
  B[Backup job] --> P
  B --> S
  CI[GitHub Actions] --> R[Private image registry]
  R --> D[Staging / production Compose]
```

Один origin в production и через Vite proxy в dev. Сессии Django + CSRF для браузера; не хранить токены в localStorage. Никаких публичных портов БД в production. Отдельная команда/контейнер миграций, healthchecks, `service_healthy` и `service_completed_successfully` там, где применимо; нельзя запускать миграции конкурентно в каждом web worker. Redis/worker только при появлении длительных импортов/фоновых задач. Nginx обслуживает SPA (fallback на index.html только для UI), `/api/` всегда проксирует и возвращает настоящий API 404, а не HTML.

## Репозиторий (целевая структура, создаётся постепенно)

```text
it-asset-manager/
  AGENTS.md  PLANS.md  README.md
  .agents/skills/
  .github/workflows/
  docs/{adr,plans}/
  prompts/
  backend/
    pyproject.toml  uv.lock  manage.py
    config/settings/{base,dev,prod,test}.py
    apps/{accounts,organizations,people,locations,catalog,inventory,procurement,attachments,audit,reporting}/
    tests/
  frontend/
    package.json  pnpm-lock.yaml
    src/{app,features,shared}/
    tests/  e2e/
  infra/{nginx,docker}/
  scripts/
  compose.yaml  compose.prod.yaml  .env.example
```

Не создавать пустые бизнес-модули ради дерева. `inventory` владеет состоянием активов и остатков, `procurement` — закупочными метаданными, вызывает публичный сервис проведения inventory внутри общей транзакции. `audit` хранит события изменений справочников/доступа, inventory operation хранит историю складских команд; это разные данные, связаны correlation ID. Не использовать Django admin для обхода складских сервисов; модели истории/остатков недоступны на запись через него.

## API

- `/api/v1/health/live`, `/api/v1/health/ready` (минимум информации, readiness проверяет БД).
- `/api/v1/auth/{csrf,login,logout,me}`, `/api/v1/organizations`; org-scoped `/api/v1/organizations/{org_id}/...` (people, locations, categories, item-models, assets, stock-balances, operations, receipts, attachments).
- Команды: `POST .../operations` (тип операции и строки, `Idempotency-Key`), `POST .../operations/{id}/post`, при необходимости `.../reverse` (контролируемая компенсация). Не дублировать проводки в специализированных endpoint: receipts используют тот же сервис. Точные payload и пути формализовать в OpenAPI в своём этапе.
- Серверные фильтры по складу, статусу, категории, сотруднику, поиску; белый список сортировок, стабильный tie-breaker UUID; default page 25, max 100. Ошибки 400 (валидация), 401/403 по контракту auth, 404 (нет/чужой объект), 409 (конфликт состояния или idempotency mismatch). DRF session auth может возвращать 403 для неаутентифицированного запроса; закрепить поведение контрактом и тестом, а не рассчитывать на 401 по умолчанию.
- Единый формат ошибок `code`, `message`, `field_errors`, `request_id`; не раскрывать SQL/stack trace. UTC ISO-8601, decimal как строки, UUID идентификаторы.
- OpenAPI snapshot или CI-generated diff, типизированный клиент; проверка schema generation и drift в CI. API версионируется; не ломать существующих клиентов без ADR/миграции.

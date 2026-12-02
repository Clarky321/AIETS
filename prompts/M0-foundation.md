# Первый главный промпт для Codex — M0 Foundation

Ты выступаешь ведущим разработчиком нового корпоративного проекта IT Asset Manager. Владелец продукта — я. Твоя задача сейчас — реализовать только M0 (инженерный фундамент), а не всю систему. В корне проекта уже находится набор проектной документации.

1. Прочитай `AGENTS.md`, `PLANS.md`, `README.md`, `docs/STATUS.md`, `docs/ROADMAP.md` (M0), `docs/ARCHITECTURE.md`, `docs/PRODUCT.md`, `docs/DOMAIN.md`, `docs/SECURITY.md`, `docs/DELIVERY.md`, `docs/DECISIONS.md` и ADR. Применяй `$milestone-delivery` и `$ci-release` либо прочитай соответствующие SKILL.md вручную, если IDE не обнаружила навыки.
2. Проверь текущее рабочее дерево, git branch/status, доступные Python, uv, Node, pnpm, Docker/Compose и network/package registry. Не затирай существующие файлы, не создавай новый worktree/remote/репозиторий, не пушь без моей команды. Если git ещё не инициализирован — сообщи и продолжи безопасную часть; не создавать remote. Если чистый git позволяет, используй `feat/m0-foundation`. Если ветка/среда блокирует шаг, явно опиши это.
3. Создай `docs/plans/M0-foundation.md`: scope, план M0.1–M0.4, критерии, риски, результаты. Уточни и запиши ADR 0001, используя официальные compatibility docs. Предлагаемый стек: Python 3.13 + Django 5.2 LTS + DRF, PostgreSQL 17, React + TypeScript + Vite, Node 24 LTS, uv/pnpm, Docker Compose, Gunicorn/Nginx, GitHub Actions. Установи совместимые стабильные версии, закрепи lock-файлы и версии образов. Не добавляй неиспользуемые пакеты, Redis, Celery, Kubernetes или микросервисы. Не требуй подтверждения обратимых технических решений внутри M0, записывай их; бизнес-решения не реализовывай заранее.
4. Реализуй backend в `backend/`: settings base/dev/test/prod, custom User до первой миграции (без полноценного auth UI), минимальные DRF endpoints `/api/v1/health/live`, `/api/v1/health/ready` (DB readiness с 503 при недоступности), OpenAPI и тесты. Не раскрывай secrets, DB host или trace в health. Используй PostgreSQL для интеграционных тестов. Подготовь команды lint, format check, typecheck, migration drift, pytest.
5. Реализуй frontend в `frontend/`: React/TS/Vite, минимальная русскоязычная страница состояния приложения с реальным запросом API через типизированный клиент; loading/ready/unavailable/error. Без моковых бизнес-данных и фиктивных кнопок. ESLint/Prettier, tsc, Vitest, production build. Контракт API генерируется и проверяется на drift. Заранее не создавай десятки пустых модулей.
6. Реализуй Docker Compose и infra: multi-stage Dockerfiles, DB persistent volume, healthcheck, one-shot migration job, Nginx (SPA fallback только на UI; `/api/` проксируется как API), Gunicorn, non-root app, `.env.example` без настоящих секретов, `.gitignore`, `.dockerignore`. Dev start на Windows/Linux, production-shaped config без публикации DB. Подготовь README с реально проверенными командами и портами, без опасных `down -v` по умолчанию.
7. Настрой `.github/workflows/ci.yml` (или обоснованное разбиение): frozen installs, backend PostgreSQL migration/tests/lint/typecheck, frontend lint/typecheck/tests/build, OpenAPI/typed-client drift, Docker build + smoke, базовое сканирование секретов/зависимостей. Permissions минимальные, actions проверенные SHA, no production secrets. На M0 не выполняй production deployment или push образов; если remote отсутствует, честно пометь CI как не запущенный в GitHub, но проверь локальные аналоги.
8. Прогони проверки на доступной среде. Проверь свежие миграции, ready/live, недоступную БД (503), настоящий API 404, SPA routing и Compose start. Если Docker/registry недоступны, не подменяй тесты моками и не объявляй их пройденными; выполни независимые проверки, запиши команды и блокеры. Исправь ошибки в пределах M0.
9. Обнови `README.md`, `docs/STATUS.md`, план M0 и ADR; отчитайся по каждому критерию M0. Не переходи к M1 без новой задачи. Не создавай Organization, Employee, Location, ItemModel, AssetUnit, StockBalance или складские операции на этом этапе. Никаких реальных данных сотрудников/компании в тестах.

## Формат финального отчёта

- Milestone и итог: COMPLETE / PARTIAL / BLOCKED.
- M0.1–M0.4: что сделано, какие файлы созданы, ссылки на решения.
- Версии технологий и проверенные команды запуска.
- Таблица критериев приёмки: проверка, команда, результат, exit code, количество тестов где применимо.
- CI: локальная проверка отдельно от реального GitHub run.
- Ограничения, ошибки, риски и необходимые действия владельца.
- Git branch/status/commit (если создан), без выдуманного PR/push.
- Предложение следующего отдельного задания M1.1, без его реализации.

Начни с проверки среды и плана, затем реализуй M0 в текущем рабочем каталоге. Продолжай безопасные шаги самостоятельно; не останавливайся на одном описании архитектуры. Не выходи за scope.

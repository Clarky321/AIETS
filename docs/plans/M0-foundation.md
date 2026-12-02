# План M0 — инженерный фундамент

Цель — запустить воспроизводимый базовый экземпляр IT Asset Manager на чистом PostgreSQL и проверить путь от браузера до базы. Критерии определены в [дорожной карте](../ROADMAP.md#m0--foundation--инженерный-фундамент) и [ТЗ](../../prompts/M0-foundation.md).

## Границы и исходное состояние

На `main` в `0bd2960` была только документация. Рабочее дерево чистое, существующий `origin` доступен. Для M0 создана ветка `feat/m0-foundation`.

В M0 входят каркас Django/DRF, пользователь и начальная схема, health API, типизированная страница состояния, локальная инфраструктура и CI. Организации, роли, вход и складские сущности относятся к последующим этапам. Публикация образов и развёртывание относятся к M7.

## Шаги и критерии

- [x] **M0.1.** Проверить хост, registry и официальные матрицы совместимости. Закрепить инструменты, зависимости и образы. Принять [ADR 0001](../adr/0001-stack.md), добавить env-шаблон и ignore-файлы. Проверить установку по lock-файлам.
- [x] **M0.2.** Настроить Django с PostgreSQL во всех профилях. Сгенерировать первую миграцию для accounts и компонентов Django. Проверить UUID-пользователя, отсутствие дрейфа, свежую миграцию и повторный запуск. Реализовать live, ready и API 404, сгенерировать OpenAPI и TypeScript. Проверить реальный 503 без деталей подключения и четыре состояния страницы.
- [x] **M0.3.** Собрать production-shaped стек и локальный override. Проверить отдельную миграцию, non-root Gunicorn и Nginx, маршрутизацию API и SPA, выключение и восстановление PostgreSQL, сохранение начальной схемы на томе после пересоздания контейнеров.
- [x] **M0.4, локально.** Настроить GitHub Actions с frozen installs, закреплёнными actions, проверками кода и контракта, Compose smoke и сканированием. Выполнить локальные аналоги и обновить README, ADR и STATUS.
- [x] **M0.4, GitHub.** Проверка опубликованной ревизии выполнена в [M0.5](M0.5-development-workflow.md).

## Контракт и миграции

Публичные GET `/api/v1/health/live`, `/api/v1/health/ready` и схема `/api/v1/schema`. Live проверяет процесс, ready выполняет короткое чтение в PostgreSQL. Приложение использует стандартные механизмы Django auth и сессий без пользовательских auth endpoints. React читает readiness по тому же origin и отображает ожидание, готовность, отказ БД или ошибку запроса.

Исходной прикладной схемы нет. Первое применение миграций создаёт таблицы Django и accounts. Повторное применение не должно менять схему. Для отката образа сначала проверить совместимость схемы. Сохранить том и бэкап перед изменениями на используемой базе.

## Риски и проверка

- На Windows Linux-движок Docker исходно остановлен. Проверить запуск, доступ к образам, порты и настройки Compose отдельно от тестов пакетов.
- Контракт должен воспроизводиться на Windows и Linux. Генерировать оба артефакта одной командой и проверять дрейф в CI.
- Недоступная БД должна давать 503 в пределах таймаута UI, включая случай разрыва после успешного запуска. Использовать остановку тестового сервиса PostgreSQL для интеграционного сценария.
- Нативные production settings требуют явных секретов и допустимых хостов. Проверять, что в production-shaped Compose публикуется только прокси.
- GitHub Actions для изменений на локальной ветке требует появления этой ревизии на GitHub. Зафиксировать отдельно фактическую проверку workflows и наличие запуска.

## Фактические проверки

02.12.2026. Windows с PowerShell 7.6.9, Git 2.55.0, Python 3.13.13, Node 24.22.2, Docker Engine 29.9.2 в режиме Linux и Compose 5.6.1. Docker Desktop был остановлен и запущен через `docker desktop start`. PyPI, npm, Docker Hub и `origin` доступны. Backend также проверен в Linux на Python 3.13.18, frontend на Node 24.23.0.

| Проверка | Выполненная команда | Результат |
|---|---|---|
| Установка зависимостей | `uv sync --locked`, `corepack pnpm install --frozen-lockfile` на Windows, `pnpm install --frozen-lockfile` в Linux | 0 |
| Backend | `uv run --frozen ruff check --config pyproject.toml . ../scripts`, `uv run --frozen ruff format --check --config pyproject.toml . ../scripts`, `uv run --frozen mypy`, `uv run --frozen python manage.py check`, `uv run --frozen pytest` | 0. pytest 6/6 на обеих платформах с PostgreSQL |
| Миграции | `uv run --frozen python manage.py makemigrations --check --dry-run`, `uv run --frozen python manage.py migrate --noinput`, `uv run --frozen python manage.py migrate --check` | 0. 15 начальных миграций, повторное применение без изменений |
| Frontend | `pnpm lint`, `pnpm format:check`, `pnpm typecheck`, `pnpm test`, `pnpm build` | 0. Vitest 4/4 на обеих платформах, собраны JS и CSS |
| Контракт | `uv run --project backend --frozen python scripts/contract.py` | 0. OpenAPI и типы совпали с наборами, полученными заново |
| Compose dev и базовый режим | `docker compose config --quiet`, `docker compose -f compose.yaml config --quiet`, `docker compose up --build --wait --wait-timeout 120` с отдельными проектами и env-файлами | 0. Мигратор завершился с 0. Чистая сборка выполнена через `docker compose build --no-cache` из копии исходников без зависимостей хоста |
| HTTP и деградация | `python scripts/smoke.py --env-file <файл> --project <проект> --url <URL>` на 8080 и 18081 | 0. Ready 200 → 503 → 200, live 200 во время отказа, API 404 JSON, deep link и сборка SPA 200 |
| Браузер | `node $env:TEMP/itam-m0-browser/smoke.cjs`, Chrome 158.0.8127.89 и Playwright Core 1.65.2 | 0. Реальный API в Vite и Nginx, ответ 503 при отказе БД, 504 при остановке backend и восстановление по кнопке |
| Сохранение схемы | `docker compose down`, новый `up --build --wait`, `psql` до и после | 0. Исходная отметка применения accounts.0001 сохранена, порты backend и PostgreSQL не опубликованы. UID 10001 у Gunicorn, 101 у Nginx |
| Django production settings | `python manage.py check --deploy --fail-level WARNING` внутри backend с включённым TLS-режимом и обеими опциями HSTS | 0. Базовые параметры также проверены HTTP-запросами, ожидаемые коды 301, 200 за доверенным proxy header и 200 для локального live |
| Безопасность | `gitleaks git --redact --no-banner`, `gitleaks dir --redact --no-banner`, `pip-audit --require-hashes -r <export>`, `pnpm audit --audit-level high`, `trivy image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1` | 0. Gitleaks проверил историю и файлы-кандидаты, аудиты зависимостей не сообщили находок. Оба runtime-образа прошли заданную политику Trivy |
| CI | `actionlint -color=false .github/workflows/ci.yml`, `gh run list --limit 3 --json status,conclusion,workflowName` | 0. Workflow валиден локально, GitHub вернул пустой список запусков |

Первый аудит образов обнаружил исправляемые уязвимости. Образ backend обновляет Debian `libzstd1` и исключает установщик pip из runtime. Для web выбран Alpine с исправленным Nginx 1.30.8 и обновлёнными BusyBox/OpenSSL. Повторные сборка, smoke и Trivy прошли. pnpm зафиксировал исключения из минимального возраста для двух точных версий Vite и React-плагина. Frozen install и аудит с этими версиями прошли.

Предшествующей прикладной схемы нет. Проверены пустая БД, повтор миграции и сохранение истории на томе. Полноценный restore и корпоративная TLS-терминация относятся к пилоту M7.

## Исходный итог M0.1–M0.4

**M0 — PARTIAL на момент завершения M0.4.** Локальные критерии выполнены. Подтверждение в GitHub Actions ожидает публикации ревизии с разрешения владельца. Изменения в рабочем дереве ветки `feat/m0-foundation`, исходный HEAD `0bd2960`. Завершение M0 продолжено в [M0.5](M0.5-development-workflow.md). В его объём входят регламент, CLI, E2E, PR и проверка итоговой ревизии. Текущий статус ведётся в [STATUS](../STATUS.md).

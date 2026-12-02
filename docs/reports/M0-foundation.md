# Отчёт о M0 — Foundation

## Статус

**READY_FOR_REVIEW.** Локальные и удалённые проверки M0.1–M0.5 прошли. Итоговый SHA и итог проверки этой ревизии указаны в [PR #1](https://github.com/Clarky321/AIETS/pull/1). Приёмку проводит владелец.

| Подэтап | Результат |
|---|---|
| M0.1 | Инвентаризовано окружение, зафиксированы стек, lock-файлы, образы и шаблон `.env`. [ADR 0001](../adr/0001-stack.md) |
| M0.2 | Django/DRF, начальная схема PostgreSQL и User с UUID, типизированный API и русскоязычная страница состояния. [Контракт](../../openapi.yaml) |
| M0.3 | Docker Compose, отдельная миграция, non-root Gunicorn и Nginx, сохранение базы в томе. [Конфигурация](../../compose.yaml) |
| M0.4 | Frozen installs, lint, typecheck, тесты, контроль контракта, сборка и security baseline. [Исходная проверка](../plans/M0-foundation.md) |
| M0.5 | Разрешённый Git-процесс, руководство по приёмке, Python CLI, Windows BAT, Playwright, общие локальные и CI-команды, отчёты и артефакты. [План](../plans/M0.5-development-workflow.md) |

Архитектурное дополнение M0.5 — изолированный Compose для проверок с динамическими loopback-портами PostgreSQL и Nginx. Код запуска и CI используют общий проверочный сценарий. Состояние исходников и метки runtime-образов выводятся отдельно. Схема приложения и API сохраняют контракт M0.

## Файлы и команды

- [scripts/project.py](../../scripts/project.py) — `doctor`, `start`, `stop`, `restart`, `status`, `logs`, `smoke`, `test`, `verify`, `contract`. Общие операции в `project_runtime.py`, проверочные группы и отчёты в `verification.py`.
- [tools/windows](../../tools/windows/) — девять BAT-обёрток, диспетчер и передача exit code.
- [frontend/e2e](../../frontend/e2e/) и `playwright.config.ts` — два сценария обычной работы и два реальных отказа с восстановлением.
- [ci.yml](../../.github/workflows/ci.yml) — проверка итоговой ревизии для PR, main и ручного запуска. Использует `verify --ci`.
- [DELIVERY](../DELIVERY.md), [TESTING](../TESTING.md), [README](../../README.md), AGENTS, PLANS, STATUS, ROADMAP, DECISIONS и навыки `milestone-delivery`, `ci-release`, `project-verification` описывают рабочий процесс и приёмку.

## Локальные результаты

| Проверка | Команда | Результат и exit code |
|---|---|---|
| Автоматизация | `py -3.13 -m unittest discover -s scripts -v` | 8 тестов, 0 |
| Инструменты и BAT | `01-doctor.bat --profile all`, цикл `02-start` → `03-status` → `04-smoke` → `06-verify --quick` → `07-logs` → `08-restart --build` → `09-stop`, `05-test --group frontend` | Проверены CMD, PowerShell, другая директория с пробелами и кириллицей, старт, логи и сохранение тома. Сценарий успеха 0. Status после stop вернул 1, неверный аргумент вернул 2 |
| Backend и миграции | `verify --full` | PostgreSQL, 6 тестов, чистая миграция, отсутствие дрейфа, повтор без изменений. 0 |
| Frontend, линтеры и сборки | `verify --full` | Vitest 4 теста, Ruff, mypy, ESLint, Prettier, tsc, сборка двух образов и SPA. 0 |
| OpenAPI | `verify --full` | Схема и TypeScript без дрейфа. 0 |
| E2E Chromium | `verify --full` с Playwright Test 1.65.2 | 2 обычных и 2 аварийных теста. Все 4 прошли. Проверены 503, ошибка при остановке backend и кнопка повторной проверки. 0 |
| Защита аварийного режима | `pnpm exec playwright test --project outages --grep PostgreSQL` вне тестового проекта | Ожидаемый отказ с кодом 1 до остановки сервиса. Созданы trace и PNG |
| Безопасность | `verify --full`, Gitleaks на staged diff перед коммитами | Gitleaks, pip-audit, pnpm audit и Trivy прошли. Trivy применял фильтр исправляемых HIGH/CRITICAL. 0 |
| Конфигурация GitHub и Codex | `actionlint -color=false .github/workflows/ci.yml`, `quick_validate.py` | Workflow и метаданные трёх навыков валидны. 0 |

Исправлены два дефекта Windows CLI, обработка вывода в перенаправленной консоли и строковый результат команды logs, который ошибочно приводил к коду 1. Повторный запуск полного набора также выявил гонку в тесте восстановления backend. Ожидание привязано к результату повторного запроса из браузера, поскольку разные подключения получали 200 и 502 в короткий интервал после запуска Gunicorn. Повторные `verify --full` и `test --group e2e` успешны.

JSON и Markdown отчёты находятся в `artifacts/verification/`. Постоянный отчёт хранит результаты, временные файлы и логи исключены из Git.

## Git и CI

Ветка `feat/m0-foundation`, основание `0bd2960`. Созданы коммиты:

- `5948835` — `feat(m0): implement the engineering foundation`
- `4757763` — `feat(m0.5): add development CLI and browser verification`
- `a727542` — `ci(m0.5): run unified verification and publish diagnostics`
- `ef016a2` — `docs(m0.5): document delivery, verification and acceptance`
- `c3c871c` — `test(m0.5): wait for browser recovery through the retry control`

Последняя функциональная ревизия — `c3c871c8db0d43cb0b97a55b8d5e012848af69d5`. На ней обязательный [Verify M0](https://github.com/Clarky321/AIETS/actions/runs/46969569611) завершился успехом, отчёт CI содержит **32 PASS** и чистое рабочее дерево. Итоговый SHA с записью о передаче на приёмку и результаты проверки этого SHA указаны в [PR #1](https://github.com/Clarky321/AIETS/pull/1).

Обязательная проверка этапа — **Verify M0**. GitHub API сообщил, что remote публичный и `main` без branch protection или активных правил. Перед регулярными слияниями владелец может установить защиту `main` и сделать **Verify M0** обязательной проверкой GitHub. Базовые правила требуют зелёного CI независимо от настройки защиты.

## Ручная приёмка

1. Откройте PR. Сверьте проверенный SHA в отчёте PR с последней ревизией и успешным **Verify M0**.
2. Из корня скопируйте `.env.example` в `.env` и заполните тестовые значения по [README](../../README.md). Запустите Docker в режиме Linux.
3. Выполните `python scripts/project.py doctor` и `python scripts/project.py start --build`. На Windows можно использовать `tools/windows/01-doctor.bat` и `02-start.bat --build`.
4. Откройте `http://127.0.0.1:8080/`. Проверьте статус «Сервис готов к работе» и кнопку «Проверить снова». Повторите на `/status/nested`.
5. Запустите `python scripts/project.py verify --quick`. Для повтора тестов отказа используйте `python scripts/project.py test --group e2e`. Отчёт сохранится в `artifacts/verification/`.
6. Выполните `python scripts/project.py stop` и повторно `start`. Убедитесь, что приложение доступно. Команды сохраняют том.
7. Подтвердите приёмку точного SHA в PR или перечислите требуемые корректировки.

Откат приложения требует совместимой схемы и сохранённого тома. TLS на реальном корпоративном домене, отдельные эксплуатационные роли PostgreSQL, публикация образов и проверка восстановления из резервной копии относятся к M7. Следующий функциональный этап после принятия и слияния M0 — M1.1 по отдельному заданию.

## Запись о приёмке

03.12.2026 владелец принял `b7765cee8ee758b4e8a86ddf79302b16f3d80e88`. После проверки чистоты дерева, успешных checks и отсутствия конфликтов выполнен squash merge PR #1. Ветка `main` обновлена до `92640f8645de1cde2c8e93f27d7dec8a92e89fa0`, её дерево совпадает с принятой ревизией. Итоговый статус — COMPLETED. [PR #1](https://github.com/Clarky321/AIETS/pull/1) · [CI после слияния](https://github.com/Clarky321/AIETS/actions/runs/46977911725)

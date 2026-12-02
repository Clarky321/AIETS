# Проверка AIETS

Требования для полной проверки — Python 3.13, uv 0.13.12, Node.js 24 LTS, pnpm 12.25.1, Git, Docker Engine в режиме Linux и Compose v2 или новее. Точные версии проекта указаны в [ADR 0001](adr/0001-stack.md). Документация Playwright описывает установку браузера и диагностику. [Playwright в CI](https://playwright.dev/docs/ci-intro)

## Режимы проверки

```sh
python scripts/project.py verify --quick
python scripts/project.py verify --full
python scripts/project.py verify --ci
```

- **QUICK** проверяет окружение и уже запущенное приложение. Можно передать `--url` для удалённого экземпляра или `--project` и `--env-file` для локального. HTTP smoke выполняет только запросы чтения.
- **FULL** устанавливает зависимости по актуальным lock-файлам. Проверяет CLI, формат, lint, типы, контракт, миграции, backend/frontend, Docker-сборку, HTTP, Chromium и сканеры безопасности.
- **CI** выполняет те же проверки без интерактивного ввода. На Linux устанавливаются системные зависимости Chromium. Markdown-сводка записывается в GitHub Actions, если доступен `GITHUB_STEP_SUMMARY`.

Для выборочного запуска используйте `python scripts/project.py test --group backend|frontend|quality|e2e|all`, подставив одну группу. `backend` запускает PostgreSQL с чистой схемой, `e2e` создаёт полный тестовый стек, `frontend` выполняет Vitest, `quality` проверяет CLI, lint, формат и типы. `all` объединяет эти группы. Проверка дрейфа отдельно — `python scripts/project.py contract`. Генерация — `python scripts/project.py contract --write`.

## Изоляция и E2E

Полная проверка не требует рабочего `.env`. Она создаёт проект `aiets-verify-<случайный ID>` с временными паролями, тестовой БД и собственным томом. PostgreSQL и Nginx получают динамические loopback-порты. Pytest выделяет отдельную базу внутри тестового PostgreSQL. После проверки удаляются только созданные ею ресурсы. Обычные `stop` и `restart` сохраняют том.

Playwright Test 1.65.2 запускает два проекта. `browser` проверяет обычную работу и вложенный маршрут SPA. `outages` проверяет реальные отказы PostgreSQL и Gunicorn с восстановлением обоих сервисов. Перед остановкой проверяются идентификатор проекта, loopback-порт веб-сервиса и метка контейнера. Используйте `test --group e2e`, чтобы автоматически создать подходящий стек.

Для обычной проверки на уже запущенном приложении задайте `AIETS_E2E_BASE_URL` и из `frontend/` запустите `corepack pnpm exec playwright test --project browser`. По умолчанию используется `http://127.0.0.1:8080`. Установка браузера — `corepack pnpm exec playwright install chromium`.

## Результаты и диагностика

Отчёты `report.md` и `report.json` сохраняются в `artifacts/verification/<датавремя-ID>/`. В отчёте указаны режим, ревизия, статус рабочего дерева, проверки, длительности и коды возврата. `PASS` означает успешное завершение команды, `FAIL` — сбой, `BLOCKED` — недоступную предпосылку, `SKIP` — проверку за рамками выбранного режима. Общие коды `verify` — 0 при успехе, 1 при ошибке, 2 при блокировке и 130 при прерывании.

При ошибке откройте причину в отчёте, затем `compose.log` и содержимое `e2e/`. Playwright сохраняет trace и снимок при сбое. Открыть trace можно командой `corepack pnpm exec playwright show-trace <путь-к-trace.zip>`. CI загружает отчёт и артефакты только выделенного тестового стека. Git игнорирует весь каталог `artifacts/`.

Проверка безопасности включает Gitleaks для истории и файлов-кандидатов, audit Python и pnpm по lock-файлам и Trivy для собранных runtime-образов. Политика Trivy блокирует находки HIGH/CRITICAL с доступным исправлением. Ошибка загрузки базы сканера тоже останавливает приёмку. Используйте тестовые данные при сборе логов и trace.

При сбое рабочего запуска проверьте `doctor`, `status` и `logs --tail 100 migrate backend web`. Если миграция завершилась ошибкой, сохраните том и изучите журнал мигратора. При конфликте порта измените `WEB_PORT` в локальном env-файле.

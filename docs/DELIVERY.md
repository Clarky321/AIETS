# Доставка, CI/CD и эксплуатация

## Git и рабочий процесс

Приватный репозиторий (предлагается GitHub). `main` — защищённая стабильная ветка; короткоживущие `feat/mX.Y-...`, `fix/...`; PR с обязательными проверками и review владельца. Отдельная `develop` не нужна до необходимости долгоживущей интеграционной ветки. Conventional Commits (`feat(inventory): ...`, `test: ...`, `docs: ...`), один PR на обозримый подэтап, squash merge по политике владельца. Теги `v0.x.y`, changelog, не force push. Не пушить/мержить без запроса. Branch protection и secrets настраивает владелец, если у Codex нет прав.

## Pipeline CI (M0+)

| Job | Проверки |
|---|---|
| backend | frozen uv sync, Ruff check/format, mypy, Django system checks, migration drift (`makemigrations --check --dry-run`), migrate + pytest на PostgreSQL service |
| frontend | frozen pnpm install, ESLint, Prettier check, tsc, Vitest, production build |
| contract | OpenAPI generate/validate; regenerate typed client, diff с committed contract |
| integration | compose build/up, readiness, smoke API и SPA; на M1+ Playwright, тесты роли/изоляции/операций |
| security | secret scanning, dependency audit (pip-audit/OSV или аналог и pnpm audit), image scan (Trivy или аналог), SBOM при release |
| release | только protected main/tag после успешных jobs: OCI images backend и web, SHA tags/digests, SBOM, changelog, publish private registry |

PR из недоверенной ветки не получает production secrets. GITHUB_TOKEN минимальных permissions; actions закреплять на проверенных SHA, версии dependency lock; обновления отдельным PR. Кэш не заменяет frozen install. Сканирование настроить с явной политикой high/critical и документированными исключениями (срок и причина), не бесконечно игнорировать. Артефакты CI не содержат prod данных. Проверки M0 работают на чистом checkout; будущие jobs добавлять по появлению функционала. Не писать пустые fake tests. CI может быть не запущен без remote — локальный результат честно отличать от GitHub Actions.

## CD (M7)

1. Build once: проверенные immutable digests образов. Deploy staging (ручной/авто по политике), только synthetic data или обезличенные данные.
2. Production deploy через protected environment, ручное approval, ограниченный доступ к хосту. По умолчанию внутренний Linux VM, Docker Compose. Не выставлять SSH/DB в интернет ради CI. Если GH runner не видит LAN, оператор вручную тянет проверенные образы или выделяется изолированный trusted deploy runner; PR jobs не выполнять на таком runner.
3. До миграций сделать проверяемый backup БД и media, проверить свободное место, записать текущие digests. Остановить запись, если миграция несовместима. Выполнить один migration job; затем обновить services и проверить readiness/smoke/login/operations read.
4. Rollback образа только при совместимой схеме; иначе согласованный forward fix/restore с риском потери новых операций. Нельзя автоматически `down -v`, откатывать БД или терять новые данные. Задокументировать RTO/RPO.

## Локальная среда (целевой интерфейс M0)

- Windows 11 + Docker Desktop Linux containers / WSL2 либо Linux. Репозиторий в одном месте, Compose без platform-specific абсолютных путей. `.env.example` → `.env` локально; `.env` игнорируется Git.
- `docker compose up --build -d`, `docker compose ps`, `docker compose logs`, `docker compose down` (без `-v`). В README указать фактически проверенные порты, health endpoints, миграции, команды тестов. Рекомендуемый local web port 8080, frontend Vite native 5173 и backend native 8000, но закрепить после проверки. БД не публиковать без необходимости; если native workflow требует port — dev override на loopback.
- Runtime non-root для application, ограничить ресурсы, log rotation, read-only filesystem где возможно; отдельные persistent volumes DB/media, корректные владельцы/UID. Health readiness проверяет доступность БД, liveness — живой процесс; graceful shutdown.

## Резервное копирование и поддержка

Предварительно: 2–4 vCPU, 8 GB RAM, 100 GB SSD для пилота; ёмкость файлов измерять отдельно. Это стартовая оценка, не SLA. Бэкап ежедневно и перед обновлениями; согласовать RPO ≤ 24h, RTO ≤ 4h как целевые для пилота. Согласованная точка DB+media (остановка записей/снимок согласованным способом), `pg_dump`/`pg_restore`, manifest файлов и контрольные суммы. Шифрованная копия вне VM, ограниченные ACL, retention (пример 7 daily/4 weekly, согласовать), ключи отдельно. Не хранить единственную копию на том же диске. Протестировать восстановление в изолированной среде и сравнить счётчики/суммы/хэши файлов, smoke и контрольные операции; записать время восстановления. Для более низкого RPO рассмотреть WAL/PITR.

Логи JSON/structured с request ID, состояние HTTP/DB, место на диске, ошибки backup, время операций, CPU/RAM. Интеграция с корпоративным мониторингом Zabbix/PRTG позже; старт — health endpoints и runbook. Никаких персональных данных в метриках labels. Runbook включает создание admin, миграции, обновление, backup/restore, остановку без потери данных, расследование инцидентов и контакты ответственных.

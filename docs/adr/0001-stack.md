# ADR 0001 — Модульный монолит и стек

Статус — принято для M0, 02.12.2026.

Для внутреннего ITAM нужен один самостоятельно разворачиваемый сервис с транзакционным учётом. Выбран модульный монолит в одном репозитории. Django обслуживает REST API, PostgreSQL хранит данные, React работает как SPA на том же origin. Рассматривались готовые Snipe-IT и GLPI, NestJS/Prisma и распределённые сервисы. Django даёт встроенные миграции, auth и сессии, а PostgreSQL поддерживает ограничения и блокировки для следующих этапов.

| Слой | Выбор M0 | Совместимость |
|---|---|---|
| Backend | Python 3.13 (3.13.18 в образе), Django 5.2.20 LTS, DRF 3.18.3, psycopg 3.3.9 | Django 5.2 поддерживает Python 3.13 и PostgreSQL 14+, DRF поддерживает Django 5.2 и Python 3.13. [Django](https://docs.djangoproject.com/en/5.2/releases/5.2/), [DRF](https://www.django-rest-framework.org/#requirements) |
| База | PostgreSQL 17.12 | Ветка 17 поддерживается до ноября 2029. [Политика PostgreSQL](https://www.postgresql.org/support/versioning/) |
| Frontend | Node 24 LTS (24.23.0 в образе), React 19.3.1, TypeScript 5.9.3, Vite 8.4.1 | Node 24 удовлетворяет ограничениям Vite и Vitest. TypeScript 5.9 удовлетворяет peer-ограничениям openapi-typescript 7.13 и typescript-eslint. [Node](https://nodejs.org/en/about/previous-releases), [Vite](https://vite.dev/guide/), [Генератор типов](https://openapi-ts.dev/introduction) |
| Контракт | drf-spectacular 0.30.0, OpenAPI 3.1, openapi-typescript 7.13.0 и openapi-fetch 0.17.0 | Схема генерируется из Django и валидируется до генерации типов. Клиент проверяет HTTP-код и состояние в теле ответа. [OpenAPI TypeScript](https://openapi-ts.dev/introduction) |
| Доставка | uv 0.13.12, pnpm 12.25.1, Gunicorn 27.0.1, Nginx 1.30.8, Compose и GitHub Actions | Порядок запуска задают healthchecks и успешное завершение мигратора. [Compose](https://docs.docker.com/compose/how-tos/startup-order/), [GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions) |

## Решения M0

- `accounts.User` на основе `AbstractUser` с UUID создаётся миграцией `0001_initial`. DRF по умолчанию требует сессию. Минимальный health и OpenAPI доступны анонимно. [Custom user в Django](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/#substituting-a-custom-user-model)
- Liveness проверяет HTTP-процесс. Readiness открывает подключение к PostgreSQL с двухсекундным таймаутом и выполняет `SELECT 1`. При ошибке подключения ответ 503 содержит только состояние. Nginx проксирует API как есть и применяет fallback для маршрутов SPA.
- Среда Compose использует один образ backend для мигратора и приложения. PostgreSQL хранит данные в томе. Gunicorn и Nginx запускаются от отдельных непривилегированных пользователей. Локальный override разрешает HTTP. В базовом режиме TLS завершается доверенным внешним прокси, а порты PostgreSQL и Gunicorn остаются внутри Compose. HSTS для поддоменов и preload требуют явного включения для конкретного домена.
- Установки используют `uv.lock` и `pnpm-lock.yaml`. Базовые образы закреплены тегами и дайджестами. Runtime backend получает исправленный Debian `libzstd1`. Nginx устанавливается из пакета Alpine с фиксированной версией. Проверка образов блокирует исправляемые HIGH/CRITICAL находки. [Рекомендации безопасности Nginx](https://nginx.org/en/security_advisories.html)
- UI использует React и CSS. Маршрутизатор, компоненты таблиц и библиотеки работы с формами будут выбираться при появлении соответствующих сценариев. Генератор OpenAPI и типов, статические проверки и тесты запускаются в CI на каждый PR.

Модульные границы и единая транзакционная БД важны для следующих этапов. ADR пересматривается при измеренной нагрузке, необходимости независимого развёртывания или изменении корпоративного стандарта.

# Статус проекта

Обновлено 02.12.2026.

| Этап | Статус |
|---|---|
| M0 | PARTIAL — реализация и локальная проверка завершены, GitHub Actions ожидает запуска |
| M1 | NOT_STARTED |
| M2 | NOT_STARTED |
| M3 | NOT_STARTED |
| M4 | NOT_STARTED |
| M5 | NOT_STARTED |
| M6 | NOT_STARTED |
| M7 | NOT_STARTED |
| M8 | BACKLOG |

M0 добавил Django/DRF с начальной миграцией UUID-пользователя, PostgreSQL, health API, OpenAPI/типизированный клиент, страницу состояния и Docker Compose. GitHub Actions содержит проверки backend, frontend, контракта, smoke и безопасности. Решения зафиксированы в [ADR 0001](adr/0001-stack.md).

Локально прошли 6 backend-тестов на PostgreSQL и 4 frontend-теста на Windows и в Linux-контейнерах, проверки схемы, сборки, сканирование и smoke. Проверены 503 при остановке PostgreSQL, сохранение тома и состояние страницы в Chrome. Команды и коды возврата приведены в [плане M0](plans/M0-foundation.md). Инструкции запуска находятся в [README](../README.md).

Ветка `feat/m0-foundation` содержит локальные изменения, HEAD `0bd2960`. GitHub Actions ещё не запускался для этой ревизии. После подтверждения CI и приёмки M0 владелец может поручить M1.1 отдельной задачей.

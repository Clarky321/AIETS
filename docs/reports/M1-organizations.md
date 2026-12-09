# Отчёт M1 — организации, идентификация и RBAC

**COMPLETED.** 09.12.2026 владелец принял `32a7be3e38a246c2f4748963d44ad02e18831bf0`. M1 слит в `main` на `691411de4852cdd51dfb649b23dc5f1a73fe7259`. Повторный CI в `main` выявил исчезновение версии Nginx из индекса Alpine. [Прогон после слияния](https://github.com/Clarky321/AIETS/actions/runs/48387732541)

Локальный FULL и GitHub Actions прошли. Итоговый SHA и контрольный прогон указаны в [PR #2](https://github.com/Clarky321/AIETS/pull/2). [План](../plans/M1-organizations.md)

## Принятие M0

03.12.2026 владелец принял PR #1 на `b7765cee8ee758b4e8a86ddf79302b16f3d80e88`. Обязательный CI успешен на этом SHA. Выполнен squash merge с проверкой SHA. Локальная `main` обновлена fast-forward до `92640f8645de1cde2c8e93f27d7dec8a92e89fa0`. Деревья принятого SHA и merge-коммита совпадают. M0 имеет статус COMPLETED. [PR #1](https://github.com/Clarky321/AIETS/pull/1) · [CI после слияния в main](https://github.com/Clarky321/AIETS/actions/runs/46977911725)

Состояние GitHub при проверке — `main` без branch protection и активного ruleset, права текущей учётной записи ADMIN. Рекомендуется защитить `main` правилом, требующим PR и статус `Verify M0`, запретить force push и удаление ветки. Обязательное GitHub review стоит включить, когда есть второй рецензент. Порядок приёмки конкретного SHA определён в DELIVERY. [Документация GitHub](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## Реализация

| Подэтап | Результат |
|---|---|
| M1.1 | Существующий UUID User, флаг platform admin, Django sessions, CSRF для входа, выхода и записи. Безопасное создание platform admin и локальных аккаунтов командами. |
| M1.2 | Создание и архивирование организации, первый org admin, управление ролями и членством, защита последнего администратора, переключатель с отменой запросов старого контекста, повторяемый dev seed. |
| M1.3 | Сотрудники и подразделения, страницы и поиск, дерево, архив и деактивация, аудит доступа и изменений справочников. Составные FK запрещают межорганизационные связи на уровне PostgreSQL. |

Код расположен в `backend/apps/{accounts,organizations,people,audit}`, `frontend/src/workspace` и `frontend/e2e`. OpenAPI и типы клиента воспроизводятся из API. [ADR 0002](../adr/0002-tenancy.md) · [OpenAPI](../../openapi.yaml)

## Миграции и эксплуатация

Пять миграций M1 аддитивны. На PostgreSQL собрана схема M0, добавлен синтетический UUID-аккаунт, затем применён M1. Тот же аккаунт сохранился с прежним UUID и `is_platform_admin=false`. Повторный запуск мигратора не изменил схему. Для отката сделайте резервную копию и проверьте совместимость образа. Схемный откат, удаляющий новые таблицы и данные, требует отдельного решения.

Платформенная роль сама по себе открывает только системные маршруты. Аудит общего входа остаётся системным, журнал организации доступен участникам с соответствующей ролью. Синтетический seed запускается отдельно. Настройка корпоративного TLS, прокси и отдельных ролей БД относится к пилоту M7. Проверка активных назначений при деактивации войдёт в этап складских выдач.

## Результаты локальной проверки

| Проверка | Выполнено | Итог |
|---|---|---|
| FULL | `py -3.13 scripts/project.py verify --full` | 33 проверки, код 0 |
| PostgreSQL и backend | В составе FULL `makemigrations --check --dry-run`, `migrate --check`, `migrate --noinput`, `pytest` | 20 тестов. Подтверждены CSRF, ограничения ролей, A/B/AB, отзыв, запрет межорганизационных связей и гонка отзыва администраторов |
| Frontend и OpenAPI | Ruff, mypy, ESLint, Prettier, tsc, Vitest и генерация контракта в FULL | 5 frontend-тестов, без дрейфа. Старый запрос отменяется, поздний ответ не появляется в контексте новой организации |
| Compose и браузер | FULL строит образы, применяет миграции, выполняет smoke и Playwright | 8 E2E, из них 4 сценария M1. Стабильная проверка выполняет вход и справочники до имитации отказов общих сервисов |
| Безопасность | Gitleaks, pip-audit, pnpm audit, Trivy в FULL | Код 0 |
| Статическая проверка CI | `actionlint -color=false .github/workflows/ci.yml` | Код 0 |

## Git и удалённая проверка

Рабочая ветка `feat/m1-organizations` создана от принятой `main`. Реализация включает коммиты `7fe7573` (приёмка M0 и план), `c582c87` (backend, миграции и API), `8457a13` (UI и E2E), `5b2d358` (документация). На функциональной ревизии `5b2d3582b17665dda3921328657cb0b349f31ecc` GitHub подтвердил 33 PASS на чистом рабочем дереве. Обязательное задание сохраняет имя `Verify M0`. Контрольный SHA и его проверки указаны в PR. [Функциональный прогон CI](https://github.com/Clarky321/AIETS/actions/runs/46983121209) · [Проверки PR](https://github.com/Clarky321/AIETS/pull/2/checks)

## Ручная приёмка

1. Сверьте SHA PR с успешным CI. Запустите локальный Compose через `python scripts/project.py start --build` и проведите smoke через `python scripts/project.py verify --quick`.
2. В локальной среде создайте platform admin и обычные аккаунты. На каждом шаге задайте собственный тестовый пароль через скрытый ввод.

```sh
docker compose exec backend python manage.py bootstrap_platform_admin m1-owner
docker compose exec backend python manage.py create_local_user m1-admin
docker compose exec backend python manage.py create_local_user m1-viewer
docker compose exec backend python manage.py create_local_user m1-both
docker compose exec -e AIETS_ALLOW_DEMO_DATA=1 backend python manage.py seed_demo --admin-username m1-owner
```

3. Войдите как `m1-owner`. В «Управлении организациями» создайте четвёртую организацию и назначьте первым администратором `m1-admin`. Войдите как `m1-admin` и убедитесь, что доступны только его рабочие пространства.
4. Как администратор добавьте подразделение и сотрудника, свяжите их. Проверьте поиск, деактивацию и событие в аудите.
5. Назначьте `m1-viewer` роль «Просмотр». Откройте вторую браузерную сессию, проверьте право чтения и отсутствие действий записи. Отзовите членство в первой сессии, затем повторите поиск во второй. Интерфейс должен убрать закрытый контекст.
6. Назначьте `m1-both` оператором в двух пространствах. Переключите организацию с заполненным фильтром и проверьте, что предыдущая таблица, фильтр и формы сброшены.
7. Подтвердите текущий SHA PR или укажите требуемые корректировки. Проверьте весь цикл автоматически через `python scripts/project.py verify --full`. Команды и диагностика описаны в [TESTING](../TESTING.md).

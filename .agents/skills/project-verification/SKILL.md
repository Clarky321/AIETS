---
name: project-verification
description: Verify the AIETS toolchain, development stack and milestone checks with the project CLI. Use for startup, health diagnostics, migration or test evidence, Compose outages and verification reports.
---

# Проверка проекта AIETS

1. Из корня прочитай [порядок проверок](../../../docs/TESTING.md) и критерии текущего milestone. Проверь рабочее дерево и доступные инструменты через `python scripts/project.py doctor`. Для нативной среды добавь `--profile native`.
2. Для рабочего экземпляра используй `start`, `status`, `smoke` и `logs --tail 100 migrate backend web`. Проверь состояние мигратора, readiness и порт. Сохраняй постоянные данные при остановке и перезапуске.
3. Для локального сигнала выбери `verify --quick`. Для приёмки запусти `verify --full`; GitHub Actions использует `verify --ci`. Можно проверить отдельную группу через `test --group`, затем повторить полный набор.
4. Выполняй тесты, миграции и инфраструктурные отказы в отдельном Compose project, созданном CLI. Если тест отказа не получил подтверждение принадлежности контейнера, проверь метки и порт проекта. Не останавливай рабочие сервисы ради теста.
5. При сбое прочитай `report.json`, журнал тестового Compose и trace E2E, если он создан. Учитывай таймауты Docker и состояние PostgreSQL. Отмечай PASS для реально выполненных успешных команд. Обязательные FAIL, BLOCKED или SKIP исключают приёмку.
6. В постоянном отчёте укажи SHA, тесты, коды возврата и внешний CI. Храни диагностические файлы в `artifacts/verification/` и включай только безопасные синтетические данные.

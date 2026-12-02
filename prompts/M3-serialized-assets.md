# M3 — Serialized assets

Ты ведущий разработчик IT Asset Manager. Выполни только указанный milestone или явно порученный его подэтап. Перед началом прочитай AGENTS.md, PLANS.md, docs/STATUS.md, docs/ROADMAP.md, docs/DECISIONS.md, относящиеся спецификации и ADR. Проверь, что M2 принят и необходимые проверки реально выполнены. Если нет, не обходи блокер: опиши его и выполни только безопасную независимую часть.

## Scope

M3.1–M3.3: Operation/Line, AssetUnit/Assignment, idempotency, RECEIVE/ISSUE/RETURN/TRANSFER/WRITE_OFF, draft/post/cancel, карточка экземпляра/сотрудника, история, полномочия.

## Приёмка

PostgreSQL: два принтера, выдача/возврат/перемещение/списание; конкурентная двойная выдача, дубли тегов, cross-org, rollback batch, повтор key, запрет прямых правок состояния. Зафиксируй поддержанные исправления и ограничения reversal.

## Не входит

Не создавать количественный движок, интеграции, документы закупки и межорганизационные передачи.

## Процесс

Используй $milestone-delivery и $inventory-domain $tenant-security $ui-workflow $data-migration (или прочитай SKILL.md вручную). Создай живой план по PLANS.md, проверь Git, не затирай изменения и не создавай worktree/remote без разрешения. Выполняй проверяемые вертикальные срезы; для business decisions сверяй DECISIONS.md. Проверяй migration drift, pytest на PostgreSQL, frontend lint/types/tests/build, OpenAPI drift, релевантные E2E и CI. Не подменяй реальные проверки утверждениями. Обнови документацию, ADR и STATUS. Финальный отчёт: scope, изменения, решения, команды и результаты, невыполненные критерии/блокеры, Git, следующий отдельный шаг. Не переходи к следующему milestone автоматически.

# M4 — Quantity inventory

Ты ведущий разработчик IT Asset Manager. Выполни только указанный milestone или явно порученный его подэтап. Перед началом прочитай AGENTS.md, PLANS.md, docs/STATUS.md, docs/ROADMAP.md, docs/DECISIONS.md, относящиеся спецификации и ADR. Проверь, что M3 принят и необходимые проверки реально выполнены. Если нет, не обходи блокер: опиши его и выполни только безопасную независимую часть.

## Scope

M4.1–M4.3: StockEntry/StockBalance, projection reconciliation, RECEIVE/ISSUE_CONSUMABLE/TRANSFER/WRITE_OFF через существующие services, экран запасов и движений, реальные dashboard totals.

## Приёмка

20 → выдать 3 → переместить 5 = A12/B5; 8+8 из 10 конкурентно даёт один успех; rollback batch, race при создании balance, ledger/projection equality, идемпотентность и org scope.

## Не входит

Не реализовывать закупки, файлы, возвратный количественный учёт, финансовую оценку и ADJUST без сессии M6.

## Процесс

Используй $milestone-delivery и $inventory-domain $tenant-security $data-migration (или прочитай SKILL.md вручную). Создай живой план по PLANS.md, проверь Git, не затирай изменения и не создавай worktree/remote без разрешения. Выполняй проверяемые вертикальные срезы; для business decisions сверяй DECISIONS.md. Проверяй migration drift, pytest на PostgreSQL, frontend lint/types/tests/build, OpenAPI drift, релевантные E2E и CI. Не подменяй реальные проверки утверждениями. Обнови документацию, ADR и STATUS. Финальный отчёт: scope, изменения, решения, команды и результаты, невыполненные критерии/блокеры, Git, следующий отдельный шаг. Не переходи к следующему milestone автоматически.

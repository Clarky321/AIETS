# M6 — Stocktaking, Imports & Reports

Ты ведущий разработчик IT Asset Manager. Выполни только указанный milestone или явно порученный его подэтап. Перед началом прочитай AGENTS.md, PLANS.md, docs/STATUS.md, docs/ROADMAP.md, docs/DECISIONS.md, относящиеся спецификации и ADR. Проверь, что M5 принят и необходимые проверки реально выполнены. Если нет, не обходи блокер: опиши его и выполни только безопасную независимую часть.

## Scope

M6.1–M6.3: сессии подсчёта/расхождения, ADJUST через inventory, dry-run CSV/XLSX imports, контроль дублей и mapping, экспорт, пороги и отчёты.

## Приёмка

Проверить изменение запаса после snapshot, корректировки с правом/причиной, импорт с ошибкой без частичного проведения, повтор import, formula injection, отчёты по ledger, export isolation.

## Не входит

Не добавлять документы юридической силы, массовые cross-org операции и фоновые сервисы без необходимости.

## Процесс

Используй $milestone-delivery и $inventory-domain $tenant-security $data-migration (или прочитай SKILL.md вручную). Создай живой план по PLANS.md, проверь Git, не затирай изменения и не создавай worktree/remote без разрешения. Выполняй проверяемые вертикальные срезы; для business decisions сверяй DECISIONS.md. Проверяй migration drift, pytest на PostgreSQL, frontend lint/types/tests/build, OpenAPI drift, релевантные E2E и CI. Не подменяй реальные проверки утверждениями. Обнови документацию, ADR и STATUS. Финальный отчёт: scope, изменения, решения, команды и результаты, невыполненные критерии/блокеры, Git, следующий отдельный шаг. Не переходи к следующему milestone автоматически.

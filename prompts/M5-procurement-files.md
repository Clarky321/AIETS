# M5 — Procurement, Files & Custom fields

Ты ведущий разработчик IT Asset Manager. Выполни только указанный milestone или явно порученный его подэтап. Перед началом прочитай AGENTS.md, PLANS.md, docs/STATUS.md, docs/ROADMAP.md, docs/DECISIONS.md, относящиеся спецификации и ADR. Проверь, что M4 принят и необходимые проверки реально выполнены. Если нет, не обходи блокер: опиши его и выполни только безопасную независимую часть.

## Scope

M5.1–M5.3: поставщики, receipt и lines, атомарное проведение смешанного RECEIVE через inventory, фото/накладные в private storage, file validation/scan/quarantine, FieldDefinition и typed attributes.

## Приёмка

Receipt с принтером и 10 картриджами, повторное проведение не дублирует; rollback; изолированное скачивание, злонамеренные/oversize файлы, безопасные типы, custom field validation и исторические значения. При недоступном AV production upload документов fail closed.

## Не входит

Не делать конструктор документов, ЭДО, подпись, бухгалтерию.

## Процесс

Используй $milestone-delivery и $inventory-domain $tenant-security $ui-workflow (или прочитай SKILL.md вручную). Создай живой план по PLANS.md, проверь Git, не затирай изменения и не создавай worktree/remote без разрешения. Выполняй проверяемые вертикальные срезы; для business decisions сверяй DECISIONS.md. Проверяй migration drift, pytest на PostgreSQL, frontend lint/types/tests/build, OpenAPI drift, релевантные E2E и CI. Не подменяй реальные проверки утверждениями. Обнови документацию, ADR и STATUS. Финальный отчёт: scope, изменения, решения, команды и результаты, невыполненные критерии/блокеры, Git, следующий отдельный шаг. Не переходи к следующему milestone автоматически.

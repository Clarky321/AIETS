# M1 — Organizations, Identity & RBAC

Ты ведущий разработчик IT Asset Manager. Выполни только указанный milestone или явно порученный его подэтап. Перед началом прочитай AGENTS.md, PLANS.md, docs/STATUS.md, docs/ROADMAP.md, docs/DECISIONS.md, относящиеся спецификации и ADR. Проверь, что M0 принят и необходимые проверки реально выполнены. Если нет, не обходи блокер: опиши его и выполни только безопасную независимую часть.

## Scope

M1.1–M1.3: custom User reuse, Organization/Membership, роли и permissions, session/CSRF login/logout/me, bootstrap admin, переключатель пространства, Employee и Department, аудит доступа. Создай повторяемый dev seed трёх организаций и синтетических сотрудников.

## Приёмка

Четвёртая организация добавляется через UI/API; A/B/AB, Viewer и revoked membership тесты для list/detail/write/relations; CSRF и role escalation; сотрудник без аккаунта; cache reset.

## Не входит

Не реализовывать склады, каталог, складские операции, AD/LDAP.

## Процесс

Используй $milestone-delivery и $tenant-security (или прочитай SKILL.md вручную). Создай живой план по PLANS.md, проверь Git, не затирай изменения и не создавай worktree/remote без разрешения. Выполняй проверяемые вертикальные срезы; для business decisions сверяй DECISIONS.md. Проверяй migration drift, pytest на PostgreSQL, frontend lint/types/tests/build, OpenAPI drift, релевантные E2E и CI. Не подменяй реальные проверки утверждениями. Обнови документацию, ADR и STATUS. Финальный отчёт: scope, изменения, решения, команды и результаты, невыполненные критерии/блокеры, Git, следующий отдельный шаг. Не переходи к следующему milestone автоматически.

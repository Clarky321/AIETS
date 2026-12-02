# M7 — Production readiness & pilot

Ты ведущий разработчик IT Asset Manager. Выполни только указанный milestone или явно порученный его подэтап. Перед началом прочитай AGENTS.md, PLANS.md, docs/STATUS.md, docs/ROADMAP.md, docs/DECISIONS.md, относящиеся спецификации и ADR. Проверь, что M6 принят и необходимые проверки реально выполнены. Если нет, не обходи блокер: опиши его и выполни только безопасную независимую часть.

## Scope

M7.1–M7.3: security/perf review, E2E, release images/digests, staging/deploy workflow, runbooks, backup DB+media, restore и rollback drill, UAT/pilot plan.

## Приёмка

Реальные результаты CI, сканирования, load baseline, restore в изолированную VM, контрольные хэши/суммы, RPO/RTO, безопасный rollback. Без доступа к инфраструктуре честно обозначить незапущенный деплой.

## Не входит

Не деплоить production, не импортировать реальные данные и не пушить без явного разрешения владельца.

## Процесс

Используй $milestone-delivery и $ci-release $tenant-security $data-migration (или прочитай SKILL.md вручную). Создай живой план по PLANS.md, проверь Git, не затирай изменения и не создавай worktree/remote без разрешения. Выполняй проверяемые вертикальные срезы; для business decisions сверяй DECISIONS.md. Проверяй migration drift, pytest на PostgreSQL, frontend lint/types/tests/build, OpenAPI drift, релевантные E2E и CI. Не подменяй реальные проверки утверждениями. Обнови документацию, ADR и STATUS. Финальный отчёт: scope, изменения, решения, команды и результаты, невыполненные критерии/блокеры, Git, следующий отдельный шаг. Не переходи к следующему milestone автоматически.

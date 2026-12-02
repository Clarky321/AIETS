---
name: data-migration
description: "Use when adding or changing PostgreSQL schema, data migrations, imports, reconciliation, or backfill scripts."
---

# data-migration

1. Прочитай DOMAIN.md, DELIVERY.md. Оцени совместимость старой схемы, данные, locks, FK и возможность отката.
2. Составь migration plan: additive changes first; data backfill idempotent and batched when needed; constraints after validation. Не удаляй данные без утверждения.
3. Для импорта dry-run, mapping, errors, duplicate policy; проведение через inventory services, no direct balance edits.
4. Проверь migration on fresh PostgreSQL and previous supported schema; compare counts, ledger/balance, permissions.
5. Обнови runbook и ADR, отметь irreversible operations, backup/restore requirements. Не заявляй о безопасном rollback без теста.

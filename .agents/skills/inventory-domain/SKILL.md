---
name: inventory-domain
description: "Use when changing assets, assignments, stock, receipts, movement, write-off, inventory adjustments or inventory operation APIs."
---

# inventory-domain

1. Прочитай docs/DOMAIN.md и ADR 0003. Определи tracking mode, состояние до/после, обязательные связи и права.
2. Сформулируй инварианты (quantity >=0, unique active assignment, org consistency, ledger equals balance, no direct writes).
3. Реализуй application service в transaction.atomic: idempotency, deterministic row locks, validate under lock, apply all lines, append history, commit. Не вводи вторую реализацию проведения.
4. Добавь DB constraints и негативные tests, rollback на невалидной второй строке, повтор ключа с тем же/другим payload, конкурентные вызовы на отдельных PostgreSQL connections.
5. Проверь audit и OpenAPI; UI получает подтверждение только после commit. Для reversals документируй поддержанные случаи. Не изменяй проведённую историю.

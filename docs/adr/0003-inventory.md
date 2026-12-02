# ADR 0003 — Поштучный и количественный учёт

Статус: Proposed; детализировать на M3/M4.

Контекст: техника требует identity/assignment, расходники требуют counts. Простая таблица items(quantity, assignee) ведёт к противоречиям. Полный event sourcing сложен для команды.

Решение: ItemModel с фиксируемым tracking mode; AssetUnit и Assignment для SERIALIZED; StockEntry и транзакционная StockBalance projection для QUANTITY. Operation/Line — неизменяемая история после POSTED, сервисы с атомарностью/locks/DB constraints/idempotency. Исправление компенсирующей операцией. В MVP расход количественных запасов не требует возврата; возвратная периферия — serialized internal tag. Cross-org transfers не поддерживаются до определения правил.

Последствия: больше схем и тестов, но прозрачное состояние и история; регулярная сверка ledger и projection. Не создавать альтернативный путь изменения остатков при импорте/закупке.

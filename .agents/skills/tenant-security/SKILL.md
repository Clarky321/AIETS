---
name: tenant-security
description: "Use for organization-scoped endpoints, permissions, role changes, employee data, reports, media, or authentication."
---

# tenant-security

1. Прочитай SECURITY.md и ADR 0002. Зафиксируй actor, org, permission, object access.
2. Scope queryset до lookup; validate nested relations, bulk, counts, export, storage and caches. Deny by default; platform role не обход membership.
3. Проверь прямые UUID чужих данных, org в path/body, пользователя AB, revoked membership, read-only и escalation. CSRF на unsafe requests.
4. Для файлов проверь private storage, MIME/size, scan и authorized download, для логов — отсутствие секретов/лишних PII.
5. Запусти матрицу A/B/AB/Viewer. Не считай скрытую кнопку доказательством безопасности.

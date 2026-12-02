---
name: ui-workflow
description: "Use when implementing React views, forms, inventory tables, org switching or operation wizards."
---

# ui-workflow

1. Прочитай docs/UI.md и API contract. Используй typed API client и query keys с org.
2. Реализуй loading, empty, error, success, access denied и focus; серверные paging/search/filter.
3. Формы валидируют данные, но API authoritative. Проведение не optimistic; retry с тем же idempotency key.
4. При смене org отменяй запросы/очищай selection и cache scope. Не показывай старые данные даже на мгновение.
5. Добавь component tests и E2E реального сценария; не оставляй mock buttons или фиктивные данные.

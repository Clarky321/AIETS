# Статус проекта

Обновлено 09.12.2026 при переходе к M2.

| Этап | Статус |
|---|---|
| M0 | COMPLETED — принят владельцем и слит в main |
| M1 | COMPLETED — принят владельцем и слит в main |
| M2 | READY_FOR_REVIEW — локальные проверки и GitHub Actions прошли, требуется приёмка владельца |
| M3 | NOT_STARTED |
| M4 | NOT_STARTED |
| M5 | NOT_STARTED |
| M6 | NOT_STARTED |
| M7 | NOT_STARTED |
| M8 | NOT_STARTED |

M0 внедрил минимальный Django/DRF и PostgreSQL, health API, OpenAPI/типизированный клиент, страницу состояния и Docker Compose. M0.5 добавил единый CLI, Windows-обёртки, Playwright, CI-отчёты и регламент приёмки.

История M0 — NOT_STARTED → PARTIAL → IN_PROGRESS → CI_PENDING → READY_FOR_REVIEW. Владелец принял `b7765cee8ee758b4e8a86ddf79302b16f3d80e88`. После APPROVED этап получил COMPLETED в `main` на `92640f8645de1cde2c8e93f27d7dec8a92e89fa0`. [PR #1 и итоговый SHA](https://github.com/Clarky321/AIETS/pull/1) · [Проверки PR](https://github.com/Clarky321/AIETS/pull/1/checks). [Постоянный отчёт](reports/M0-foundation.md) · [Инструкции запуска](../README.md) · [Регламент приёмки](DELIVERY.md).

M1 — IN_PROGRESS → CI_PENDING → READY_FOR_REVIEW. Рабочая ветка `feat/m1-organizations`. [План](plans/M1-organizations.md) · [Отчёт](reports/M1-organizations.md) · [PR #2 и итоговый SHA](https://github.com/Clarky321/AIETS/pull/2).

09.12.2026 M1 принят владельцем и слит в main на `691411de4852cdd51dfb649b23dc5f1a73fe7259`. Деревья принятого SHA и коммита слияния совпадают. [PR #2](https://github.com/Clarky321/AIETS/pull/2)

M2 — IN_PROGRESS → CI_PENDING → READY_FOR_REVIEW. Ветка `feat/m2-catalog-locations`. [План](plans/M2-catalog-locations.md) · [Отчёт](reports/M2-catalog-locations.md) · [PR #3 и итоговый SHA](https://github.com/Clarky321/AIETS/pull/3)

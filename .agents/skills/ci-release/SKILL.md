---
name: ci-release
description: "Use when modifying dependency locks, Docker, GitHub Actions, CI failures, release images, deployment or restore drills."
---

# ci-release

1. Прочитай docs/DELIVERY.md, проверь среду и текущий CI. Зафиксируй воспроизводимый failure.
2. Frozen installs, pinned stable versions, minimal permissions, no secrets. Не обходи lint/tests.
3. Проверь PostgreSQL migrations/tests, frontend build, schema drift, Compose smoke, health. Проверяй logs/exit codes.
4. Release only after checks, immutable digests, staging, backup/migration/rollback plan. Production deploy, push, destructive operations только с разрешения.
5. Отчитайся отдельно о локальных checks и фактическом remote CI; restore доказывается на отдельной среде.

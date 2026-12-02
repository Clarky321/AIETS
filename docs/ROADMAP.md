# Дорожная карта разработки

Каждый milestone ведётся в собственной ветке и PR. Подэтапы фиксируются отдельными коммитами. Следующий milestone начинается после приёмки и слияния по [регламенту доставки](DELIVERY.md). Все этапы имеют требования из PRODUCT, DOMAIN, SECURITY, UI и DELIVERY. Оценки трудозатрат не фиксируем до M0 и проверки команды/инфраструктуры.

## M0 — Foundation / инженерный фундамент

[План и результаты M0](plans/M0-foundation.md) · [План финализации M0.5](plans/M0.5-development-workflow.md)

- M0.1: инвентаризация среды, ADR выбора стека, структура репозитория, gitignore, env.example, правила зависимостей и lock-файлы. Python/Django с custom User до первой миграции, Node/Vite React shell, реальные минимальные тесты.
- M0.2: PostgreSQL, Django settings, миграции только accounts/framework, health live/ready, минимальный OpenAPI, typed API client; базовый UI с реальной проверкой readiness, без фиктивных бизнес-экранов.
- M0.3: Docker multi-stage builds, compose dev и production-shaped baseline, Nginx same-origin, migration job, persistence, dev instructions для Windows/Linux. Нет публичной БД в production.
- M0.4: CI backend/frontend/contract/smoke/security baseline, frozen dependencies, lint/types/test/build, документация и отчёт.
- M0.5: регламент Git и приёмки, кроссплатформенный CLI и BAT, постоянные E2E, общая локальная и CI-верификация, PR и фактический CI на итоговом SHA.
- Приёмка: чистый checkout воспроизводим; PostgreSQL и миграции успешны; `/api/v1/health/live` и ready дают ожидаемый результат; недоступная БД → readiness 503; API 404 не становится SPA HTML; браузер отображает реальный статус; lint/typecheck/tests/build, compose smoke и schema drift проверены. CI выполнен при наличии remote или явно pending. Не добавлять организации/категории/складские модели, логин и бизнес-операции. Не начинать M1.

## M1 — Organizations, Identity & RBAC

- M1.1: Organization, Membership, roles, custom User reuse; login/logout/me/CSRF, bootstrap platform admin безопасной командой.
- M1.2: org creation/archive, org context, переключатель org, management участников и ролей; demo seed повторяемый без реальных сотрудников: три исходные организации.
- M1.3: Employee, Department, справочники, деактивация, аудит access changes, UI и API tests.
- Приёмка: добавить четвёртую организацию без изменения кода, пользователь A не видит B (включая поиск/detail/relations), AB переключается без утечек cache; отзыв membership немедленен, Viewer не пишет, org admin не повышает себя до platform admin, CSRF защищает login и запись. Employee не обязан иметь login. Архивирование не уничтожает историю. Проверки отрицательных сценариев по SECURITY.

## M2 — Catalog & Locations

- M2.1: дерево Location, виды склад/помещение/стеллаж/ячейка, can_store, запрет циклов, архивирование; UI дерево и фильтры.
- M2.2: Category, ItemType, Manufacturer, ItemModel, SKU, режимы учёта, unit=piece; справочники и формы.
- M2.3: таблицы с server-side pagination/search/filter/sort; detail pages; типизированный API, негативные проверки cross-org.
- Приёмка: произвольные места и вложенные категории, запрет циклического parent и cross-org; модели принтера и картриджа с разными tracking_mode; уникальный SKU в org, корректное редактирование справочников; archived refs нельзя использовать для новых операций. Никаких виртуальных остатков через CRUD.

## M3 — Serialized assets

- M3.1: Operation/Line, AssetUnit, Assignment, состояния, constraints, idempotency, append-only business history; явные application services.
- M3.2: RECEIVE, ISSUE, RETURN, TRANSFER, WRITE_OFF, draft/post/cancel, многопозиционная атомарность, запрет двойной выдачи. Reversal поддержать только для безопасных проверенных случаев либо документировать ограничения и процедуру исправления.
- M3.3: карточка экземпляра, выдача/возврат/списание, список/фильтры, карточка сотрудника, журнал, permission tests и E2E.
- Приёмка: принять два принтера, выдать один, повторная/конкурентная выдача не проходит, возврат в выбранный склад, перемещение, списание с причиной, история неизменна. Ошибка второй строки откатывает первую. Запрет выдачи чужому сотруднику, дубли тега, выдача DAMAGED и списание ASSIGNED. Повтор idempotency key не меняет результат. При смене режима после первой операции — отказ.

## M4 — Quantity inventory

- M4.1: StockBalance и StockEntry (ledger), DB checks/unique, сверка проекции, транзакции и locks, canonical lock order.
- M4.2: RECEIVE, ISSUE_CONSUMABLE, TRANSFER, WRITE_OFF для QUANTITY через существующий pipeline operations; права, атомарность и idempotency.
- M4.3: экран остатков и движений, мастер операции, dashboard с реальными данными; согласованные показатели и фильтры.
- Приёмка: 20 картриджей → выдать 3 → переместить 5: A=12/B=5, сумма 17. Отрицательный остаток невозможен; одновременное списание 8+8 из 10 → только один успех; rollback batch, создание balance конкурентно без дублей; ledger суммируется до balances. Повтор проведения не добавляет записи. Поштучные и количественные модели не смешиваются в строках. Тесты на PostgreSQL.

## M5 — Procurement, Files & Custom fields

- M5.1: Supplier, Receipt, ReceiptLine, документ закупки, атомарное проведение через inventory (не второй складской движок). Одна закупка может содержать модели обоих tracking modes; использовать RECEIVE с разными строками, операция одна. Дубликат doc number — предупреждение по утверждённой политике, не безусловный reject.
- M5.2: private file storage, фото модели/экземпляра, накладные PDF/DOCX/XLSX, авторизация скачивания, MIME/размер/scan/quarantine, backup media, очистка staging. Проверить права на загрузку/скачивание/удаление, не допустить public direct path.
- M5.3: FieldDefinition и typed custom attributes; required/type/range/options, версия определения; сохранение старых значений при архивации. UI для гибких характеристик, thumbnails и закупочных карточек.
- Приёмка: закупка с принтером и 10 картриджами проводится единоразово; файл видит только уполномоченная org; повтор post не дублирует активы/остатки; плохой файл отклонён, поддельный MIME/zip bomb не принимаются; поля разных типов настраиваются без миграции на каждое поле. Накладные не превращаются в бухгалтерский или юридический документ автоматически. Если AV не готов, документ upload в production отключён до приёмки.

## M6 — Stocktaking, Imports & Reports

- M6.1: сессия инвентаризации, snapshot ожидаемого количества/версии, фактический подсчёт, расхождения, разрешённая ADJUST операция с проверкой изменения после snapshot; для сериализованных — найти/отсутствует/неизвестный тег, без автоматического списания.
- M6.2: CSV/XLSX импорт справочников и начальных остатков через dry-run, mapping, отчёт строк, подтверждение, idempotency и сервисы inventory. Ограничения объёма/формул; экспорт с правами и защитой CSV formula injection. Большие фоновые импорты только при измеренной необходимости.
- M6.3: min stock по model/location, dashboard, отчёты по сотруднику, активу, складу, движениям и закупкам; корректные totals и paging. Никакого финансового valuation без отдельной спецификации.
- Приёмка: импорт с ошибкой не портит остаток; preview/подтверждение совпадают или конфликтуют при изменении данных; дубли не создаются; отчёт соответствует проводкам, изоляция экспорта; конфликт инвентаризации не перезаписывает новые движения; неизвестный актив не создаётся/списывается автоматически.

## M7 — Production readiness & pilot

- M7.1: security review (IDOR, CSRF, uploads, rate limits, secrets, append-only), индексы/EXPLAIN, нагрузочный baseline, accessibility и Playwright regression.
- M7.2: release images/digests, staging, защищённый deploy, prod secrets/TLS, migration job, monitor/logs, runbooks. Подтверждение production только человеком.
- M7.3: согласованный DB+media backup, restore drill на отдельной VM, rollback drill, RPO/RTO report. Обучение ИТ и UAT на synthetic data, затем согласованный pilot с реальными данными, импорт и sign-off.
- Приёмка: CI зелёный, релиз воспроизводим, restore доказан и замерен, нет известных незакрытых критических дефектов без формального принятия риска, межорганизационные тесты пройдены, владелец подтверждает пилот. Без production доступа не заявлять реальный деплой, оставить конкретный runbook.

## M8 — Post-MVP, по отдельным ADR

- M8.1: Active Directory/LDAP или OIDC, импорт сотрудников с контролем деактивации и mapping организации; SCCM discovery только как сверяемый импорт, не перезаписывать выдачи автоматически.
- M8.2: QR/barcode labels, печать, массовая выдача комплектов, совместимость картриджей и принтеров, связь комплектующих с ПК, ремонт и гарантии.
- M8.3: versioned document templates; акты приёма/передачи, списания, накладные, PDF/DOCX/XLSX. Снимок данных и версии шаблона, deterministic rendering, локализация, approval, документ после проведения immutable; без произвольного выполнения кода в шаблонах. Юридическую силу и обязательные реквизиты подтвердить с ответственными.
- M8.4: межорганизационная передача собственности, dual permissions/approval, correlation обеих сторон, история и документы, общий физический склад без смешивания собственников; правила согласовать до схемы.
- M8.5: S3 storage, background workers, notifications, custom roles/approval workflows — только по реальной нагрузке и потребностям.
- Приёмка: отдельный контракт и тесты каждого сценария после решения бизнес-вопросов. M8 не часть текущего MVP.

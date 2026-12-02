# Предметная модель: активы, запасы и операции

Статус: проектная спецификация. Реализовывать по M1–M6, не целиком в M0. Имена сущностей ориентировочные, окончательная схема через ADR и миграции.

## Принцип разделения

`ItemModel` — описание номенклатуры (например, HP LaserJet Pro M404n или CF259A). `AssetUnit` — один физический объект, имеющий собственный тег (серийный номер может отсутствовать). `StockBalance` — количество однотипных единиц в конкретном месте. Для возвратной периферии без заводского серийного номера использовать внутренние теги и SERIALIZED. QUANTITY в MVP означает расходуемые запасы: выдача сотруднику уменьшает склад, без активного обязательства возврата. Установка детали внутрь ПК и возвратный количественный учёт — отдельные будущие сценарии, не маскировать их выдачей.

## ER-модель

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : has
    ORGANIZATION ||--o{ MEMBERSHIP : grants
    ORGANIZATION ||--o{ DEPARTMENT : owns
    ORGANIZATION ||--o{ EMPLOYEE : owns
    DEPARTMENT o|--o{ EMPLOYEE : includes
    ORGANIZATION ||--o{ LOCATION : owns
    LOCATION o|--o{ LOCATION : parent
    ORGANIZATION ||--o{ CATEGORY : owns
    CATEGORY o|--o{ CATEGORY : parent
    ORGANIZATION ||--o{ ITEM_TYPE : owns
    CATEGORY ||--o{ ITEM_TYPE : groups
    ITEM_TYPE ||--o{ ITEM_MODEL : classifies
    ITEM_MODEL ||--o{ ASSET_UNIT : serialized
    ITEM_MODEL ||--o{ STOCK_BALANCE : quantity
    LOCATION ||--o{ STOCK_BALANCE : holds
    ASSET_UNIT ||--o{ ASSIGNMENT : history
    EMPLOYEE ||--o{ ASSIGNMENT : receives
    ORGANIZATION ||--o{ OPERATION : owns
    OPERATION ||--|{ OPERATION_LINE : includes
    OPERATION_LINE ||--o{ STOCK_ENTRY : posts
    ORGANIZATION ||--o{ SUPPLIER : owns
    SUPPLIER ||--o{ RECEIPT : supplies
    RECEIPT ||--|{ RECEIPT_LINE : has
    RECEIPT o|--o| OPERATION : posted_as
    ORGANIZATION ||--o{ FILE_OBJECT : owns
    ORGANIZATION ||--o{ AUDIT_EVENT : records
```

Схема упрощена: все org-owned сущности, включая дочерние строки, содержат или однозначно наследуют организацию; ссылки на активы/модели/склады/получателей в строках операции и вложения раскрыты ниже. Не строить произвольные polymorphic FK, если можно использовать явные связи.

## Словарь данных

| Сущность | Ключевые поля и ограничения |
|---|---|
| User | UUID, login, password hash, active, is_platform_admin; custom Django User до первой миграции; отдельный от Employee |
| Organization | UUID, unique stable slug, name, active, timezone; нет hardcode; создание и архивирование только разрешённым ролям |
| Membership | user, organization, role, active; UNIQUE(user, org); привилегии не переносятся между org |
| Department | org, code/name, parent optional, archived_at; отсутствие циклов |
| Employee | org, employee_code nullable, display_name, department nullable, email/work contact optional, active; уникальность кода в org, если задан; без обязательной учётной записи |
| Location | org, parent, kind (site, warehouse, room, shelf, bin), name/code, can_store, active; без циклов; только разрешённые для хранения узлы участвуют в операциях |
| Category | org, parent, name/code, active; дерево без циклов, уникальный код в org |
| ItemType | org, category, code, name, active; тип определяет набор доп. полей, не навязывает режим учёта всему типу |
| Manufacturer | org, name, active; нормализация и уникальность имени по политике каталога |
| ItemModel | org, type, manufacturer nullable, sku, name, model_no, tracking_mode SERIALIZED/QUANTITY, unit=piece, active, description, attributes JSONB (M5); UNIQUE(org, sku) |
| AssetUnit | org, model, asset_tag, serial_number nullable, state, location nullable, condition, version, received_at; UNIQUE(org, asset_tag); тег не переиспользуется; serial не глобально уникален, предупреждение о дубле |
| Assignment | org, asset, employee, issued_at, issued_by, return_due nullable, returned_at nullable, return_operation nullable; partial unique по asset при returned_at IS NULL; история не удаляется |
| StockBalance | org, model, location, quantity integer >= 0, updated_at; UNIQUE(org, model, location), только QUANTITY |
| Operation | org, number (unique in org), type, state DRAFT/POSTED/CANCELLED, actor, created_at, posted_at, reason, idempotency key scoped, correlation_id, reverses optional |
| OperationLine | org/operation, model, asset optional, quantity positive int, from_location/to_location nullable, employee nullable, snapshots where necessary; инварианты по типу операции |
| StockEntry | org, posted operation_line, model, location, delta signed nonzero integer; append-only; unique(line, leg); баланс = сумма проведённых entries |
| Supplier | org, name, external_ref, optional contacts, active |
| Receipt | org, supplier, document_number/date, destination, status, operation unique nullable, created_by; уникальность бизнес-документа не предполагать без решения о номерах поставщика |
| ReceiptLine | receipt, model, qty, serial/tag inputs для SERIALIZED, optional unit_cost Decimal and currency (информационно); snapshots |
| FileObject | org, storage_key random, original_name, content_type, size, sha256, uploader, created_at, state; explicit links ModelPhoto, AssetPhoto, ReceiptAttachment; no public URL |
| FieldDefinition | org, item_type, key, label, type, validation/options, required, active; UNIQUE(org, type, key); versioning правил; изменения не ломают существующие данные |
| AuditEvent | org nullable только для platform event, actor, action, entity kind/id, timestamp, request_id, sanitized change metadata; append-only application role |

### Целостность

UUID PK, индексы `(org, ...)` под запросы, FK с PROTECT/RESTRICT там, где есть история. Транзакции и проверка org на каждом пути записи обязательны. Для особо критичных межорганизационных связей (asset/model, stock/model/location, assignment/asset/employee, line/operation) использовать составные FK `(org_id, id)` с UNIQUE на целевой паре и SQL migration там, где ORM не выражает их напрямую; если отложено, ADR с обоснованием и интеграционными тестами всех сервисов. DB CHECK для локальных инвариантов; межтабличные правила сервисом и при необходимости constraint trigger. Не заявлять, что обычный FK гарантирует tenant isolation. Django `save()` не вызывает `full_clean()` автоматически. Административные импорты идут через те же сервисы.

## Состояния единичного актива

- `IN_STOCK`: есть разрешённое место хранения, нет активной выдачи.
- `ASSIGNED`: ровно одна активная выдача, место эксплуатации optional; нет доступности для складской выдачи.
- `WRITTEN_OFF`: нет активной выдачи и доступного складского местоположения; история сохраняется.
- `condition`: независимая характеристика (NEW, GOOD, DAMAGED, UNKNOWN); состояние «неисправен» не должно автоматически означать списание. На MVP запрет выдачи DAMAGED; отдельный ремонтный workflow после MVP.

| Команда | Откуда | Куда | Правила |
|---|---|---|---|
| RECEIVE | нет | IN_STOCK | создать уникальные экземпляры; serial optional; только активная модель и storage location |
| ISSUE | IN_STOCK | ASSIGNED | активный employee той же org, подходящее состояние; открыть assignment |
| RETURN | ASSIGNED | IN_STOCK | закрыть assignment, выбрать место хранения и condition |
| TRANSFER | IN_STOCK | IN_STOCK | другое место той же org; сохранить from/to |
| WRITE_OFF | IN_STOCK | WRITTEN_OFF | reason обязателен, отдельное право; сначала возврат, если выдан |

Смена сотрудника — RETURN + ISSUE как отдельные операции в MVP. Не править assignment вручную. Архивирование модели/места/сотрудника с активными зависимостями блокируется. Корректировка ошибочного списания/поступления требует контролируемой компенсирующей команды с проверкой последующих движений; MVP может запретить автоматический reversal сложных историй и потребовать явного процесса исправления. Не переписывать проведённое.

## Количественные операции

- RECEIVE: +N в destination.
- ISSUE_CONSUMABLE: -N из source, employee обязателен для сценария выдачи; расход окончательный в MVP.
- TRANSFER: -N source и +N destination в одной транзакции; source != destination, одна org.
- WRITE_OFF: -N, причина обязательна и право writeoff.
- ADJUST: знаковая разница через строку с направлением, qty >0; только отдельное право, ссылка на инвентаризацию/основание. Нулевое расхождение не создаёт проводку.
- REVERSE: только поддержанные типы с отдельным разрешением и проверкой наличия запаса/состояния, связанная запись; полная отмена проведённого документа не через DELETE.

`StockEntry` — журнал движений, `StockBalance` — транзакционно поддерживаемая проекция для чтения. Оба меняются атомарно. Уникальность balance, создание отсутствующих строк через безопасный upsert/insert conflict с последующей блокировкой. Не выполнять `read -> quantity += n -> save` без блокировки. Для batch: проверка org/permissions, порядок блокировок по стабильным ключам (asset UUID, model/location), агрегировать одинаковые legs, проверять конечный и доступный source по определённой семантике; одна невалидная строка откатывает всё. Для MVP запрет смешивать разные типы команд в одной операции; не позволять искусственно создавать запас взаимными legs. Ограниченный retry при deadlock, безопасный по idempotency.

## Порядок проведения

1. Аутентификация, проверка membership/права, проверка структуры запроса и активных объектов.
2. В `transaction.atomic()` получить/заблокировать operation draft, idempotency record (org, actor, action, key; unique) и нужные записи; повтор с тем же payload возвращает исходный результат, другой payload — 409. Не сохранять успешный ответ до commit; конкурентный retry должен увидеть committed результат или корректный конфликт. Сверить canonical payload hash.
3. Проверить статусы/остатки и все связи под блокировками; блокировать parent rows при конфликте архивации/создания связей. Использовать `select_for_update` внутри транзакции PostgreSQL, а не только тесты SQLite.
4. Обновить assets/assignments или stock_entries/balances, связать receipt и audit, перевести DRAFT в POSTED. Ошибка откатывает все действия. DRAFT не меняет запас; CANCELLED разрешено только для DRAFT.
5. Вернуть номер операции, состояние и актуальные данные. Внешние уведомления только после commit (outbox при необходимости). Файлы не считать частью DB-транзакции: staging/cleanup отдельно.

## Примеры проверки

- Принять 20 CF259A на склад A, выдать 3, переместить 5 на B → A=12, B=5. Повтор transfer с тем же ключом не меняет остаток. Попытка списать 13 из A → 409, обе проекции неизменны.
- Два запроса одновременно выдают один принтер → только один успех, один active assignment. Два запроса списывают по 8 из 10 → только один успех, остаток 2.
- Накладная из двух строк: вторая имеет чужой склад → ничего не проведено, первый asset не создан.
- Сотрудник организации B не может получить актив A, даже если оператор состоит в обеих. Одинаковый asset_tag разрешён в двух org; дубли в одной org запрещены.
- Инвентаризация сравнивает ожидаемое количество со считанным; при изменении запаса после снимка требует пересчёта/подтверждения на актуальной версии, а не молча перезаписывает остаток.

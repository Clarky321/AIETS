# Аналоги и выводы (02.12.2026)

Исследование по публичной документации, без развёртывания/нагрузочных тестов продуктов. Оценки качественные, не исчерпывающий feature audit.

| Продукт | Сильные стороны для задачи | Что не переносим в MVP |
|---|---|---|
| Snipe-IT | Активы, выдача/возврат, аксессуары, компоненты, расходники, категории | Его реализацию и полный набор функций (лицензии ПО и пр.) |
| GLPI | Организационные entities, права, разнообразные ИТ-активы, картриджи, документы | HelpDesk, автоматические агенты и ITSM-процессы |
| Odoo Inventory | Иерархические склады, перемещения, остатки, серийные номера, инвентаризации | ERP, финансовый учёт, сложные цепочки логистики |
| InvenTree | Номенклатура и физические запасы, поставщики, заказы и поступления | BOM/производство и сложное планирование |

## Решение

Спроектировать собственный продукт: ITAM + лёгкий складской контур. Ключевые абстракции — пространство организации, модель номенклатуры, экземпляр и количественный остаток, события и документы. Пользовательский интерфейс должен ускорять реальную выдачу и приёмку. Готовые продукты могли бы оказаться дешевле по стоимости владения; если задача изменится на срочное внедрение, стоит провести пилот Snipe-IT/GLPI прежде чем продолжать разработку. Сейчас пользователь явно запросил разработку собственного проекта.

## Источники

- Snipe-IT inventory: https://snipe-it.readme.io/docs/managing-assets
- Snipe-IT checkout/checkin: https://snipe-it.readme.io/docs/overview
- GLPI assets: https://help.glpi-project.org/documentation/modules/assets
- GLPI entities: https://help.glpi-project.org/documentation/modules/administration/entities
- GLPI cartridges: https://help.glpi-project.org/documentation/modules/assets/cartridges
- Odoo warehouses and storage: https://www.odoo.com/documentation/19.0/applications/inventory_and_mrp/inventory/warehouses_storage.html
- Odoo serial numbers: https://www.odoo.com/documentation/19.0/applications/inventory_and_mrp/inventory/product_management/product_tracking/create_sn.html
- InvenTree parts: https://docs.inventree.org/en/stable/part/
- InvenTree purchasing: https://docs.inventree.org/en/latest/purchasing/purchase_order/

from uuid import uuid4

from django.db import models
from django.db.models.functions import Lower


class LocationKind(models.TextChoices):
    SITE = "site", "Site"
    WAREHOUSE = "warehouse", "Warehouse"
    ROOM = "room", "Room"
    SHELF = "shelf", "Shelf"
    BIN = "bin", "Bin"


class TrackingMode(models.TextChoices):
    SERIALIZED = "SERIALIZED", "Serialized"
    QUANTITY = "QUANTITY", "Quantity"


class CatalogEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    organization = models.ForeignKey("organizations.Organization", on_delete=models.PROTECT)
    name = models.CharField(max_length=180)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=["organization", "name", "id"], name="%(class)s_scope_order")
        ]
        constraints = [
            models.UniqueConstraint(fields=["organization", "id"], name="%(class)s_org_id_unique")
        ]

    def __str__(self) -> str:
        return self.name


class Location(CatalogEntry):
    code = models.CharField(max_length=80)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children"
    )
    kind = models.CharField(max_length=12, choices=LocationKind.choices)
    can_store = models.BooleanField(default=False)

    class Meta(CatalogEntry.Meta):
        constraints = [
            *CatalogEntry.Meta.constraints,
            models.UniqueConstraint(
                fields=["organization", "code"], name="location_org_code_unique"
            ),
            models.CheckConstraint(
                condition=~models.Q(parent=models.F("id")), name="location_parent_not_self"
            ),
            models.CheckConstraint(
                condition=models.Q(kind__in=LocationKind.values), name="location_kind_valid"
            ),
        ]


class Category(CatalogEntry):
    code = models.CharField(max_length=80)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children"
    )

    class Meta(CatalogEntry.Meta):
        constraints = [
            *CatalogEntry.Meta.constraints,
            models.UniqueConstraint(
                fields=["organization", "code"], name="category_org_code_unique"
            ),
            models.CheckConstraint(
                condition=~models.Q(parent=models.F("id")), name="category_parent_not_self"
            ),
        ]


class ItemType(CatalogEntry):
    code = models.CharField(max_length=80)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)

    class Meta(CatalogEntry.Meta):
        constraints = [
            *CatalogEntry.Meta.constraints,
            models.UniqueConstraint(
                fields=["organization", "code"], name="itemtype_org_code_unique"
            ),
        ]


class Manufacturer(CatalogEntry):
    class Meta(CatalogEntry.Meta):
        constraints = [
            *CatalogEntry.Meta.constraints,
            models.UniqueConstraint(
                Lower("name"), "organization", name="manufacturer_org_name_unique"
            ),
        ]


class ItemModel(CatalogEntry):
    item_type = models.ForeignKey(ItemType, on_delete=models.PROTECT)
    manufacturer = models.ForeignKey(Manufacturer, null=True, blank=True, on_delete=models.PROTECT)
    sku = models.CharField(max_length=80)
    model_no = models.CharField(max_length=120, blank=True)
    tracking_mode = models.CharField(max_length=12, choices=TrackingMode.choices)
    unit = models.CharField(max_length=5, default="piece")
    description = models.TextField(blank=True, max_length=4000)

    class Meta(CatalogEntry.Meta):
        constraints = [
            *CatalogEntry.Meta.constraints,
            models.UniqueConstraint(
                fields=["organization", "sku"], name="itemmodel_org_sku_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(tracking_mode__in=TrackingMode.values),
                name="itemmodel_mode_valid",
            ),
            models.CheckConstraint(condition=models.Q(unit="piece"), name="itemmodel_unit_piece"),
        ]

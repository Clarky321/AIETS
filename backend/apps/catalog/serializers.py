from rest_framework import serializers

from config.api import ListParams, StrictInput

from .models import LocationKind, TrackingMode


class ManufacturerInput(StrictInput):
    name = serializers.CharField(max_length=180)


class CodedInput(ManufacturerInput):
    code = serializers.CharField(max_length=80)


class CategoryInput(CodedInput):
    # DRF collects the declared field before it binds the serializer itself.
    parent = serializers.UUIDField(source="parent_id", allow_null=True, required=False)  # type: ignore[assignment]


class LocationInput(CategoryInput):
    kind = serializers.ChoiceField(choices=LocationKind.values)
    can_store = serializers.BooleanField(required=False)


class ItemTypeInput(CodedInput):
    category = serializers.UUIDField(source="category_id")


class ItemModelInput(ManufacturerInput):
    item_type = serializers.UUIDField(source="item_type_id")
    manufacturer = serializers.UUIDField(source="manufacturer_id", allow_null=True, required=False)
    sku = serializers.CharField(max_length=80)
    model_no = serializers.CharField(max_length=120, required=False, allow_blank=True)
    tracking_mode = serializers.ChoiceField(choices=TrackingMode.values)
    description = serializers.CharField(max_length=4000, required=False, allow_blank=True)


class EntryOutput(serializers.Serializer[object]):
    id = serializers.UUIDField()
    archived_at = serializers.DateTimeField(allow_null=True)


class ManufacturerOutput(ManufacturerInput, EntryOutput):
    pass


class CategoryOutput(CategoryInput, EntryOutput):
    parent = serializers.UUIDField(source="parent_id", allow_null=True)  # type: ignore[assignment]
    parent_name = serializers.CharField(source="parent.name", allow_null=True)


class LocationOutput(LocationInput, CategoryOutput):
    parent = serializers.UUIDField(source="parent_id", allow_null=True)
    can_store = serializers.BooleanField()


class ItemTypeOutput(ItemTypeInput, EntryOutput):
    category_name = serializers.CharField(source="category.name")


class ItemModelOutput(ItemModelInput, EntryOutput):
    manufacturer = serializers.UUIDField(source="manufacturer_id", allow_null=True)
    manufacturer_name = serializers.CharField(source="manufacturer.name", allow_null=True)
    item_type_name = serializers.CharField(source="item_type.name")
    category = serializers.UUIDField(source="item_type.category_id")
    category_name = serializers.CharField(source="item_type.category.name")
    unit = serializers.ChoiceField(choices=["piece"])
    model_no = serializers.CharField(allow_blank=True)
    description = serializers.CharField(allow_blank=True)


class CatalogParams(ListParams):
    state = serializers.ChoiceField(choices=["active", "archived", "all"], required=False)
    ordering = serializers.ChoiceField(choices=["name", "-name"], required=False)


class CodedParams(CatalogParams):
    ordering = serializers.ChoiceField(choices=["name", "-name", "code", "-code"], required=False)


class TreeParams(CodedParams):
    roots = serializers.BooleanField(required=False)
    parent = serializers.UUIDField(required=False)  # type: ignore[assignment]

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        if attrs.get("roots") and attrs.get("parent"):
            raise serializers.ValidationError("Choose either root entries or a parent.")
        return attrs


class LocationParams(TreeParams):
    kind = serializers.ChoiceField(choices=LocationKind.values, required=False)
    can_store = serializers.BooleanField(required=False)


class ItemTypeParams(CodedParams):
    category = serializers.UUIDField(required=False)


class ItemModelParams(CatalogParams):
    ordering = serializers.ChoiceField(choices=["name", "-name", "sku", "-sku"], required=False)
    item_type = serializers.UUIDField(required=False)
    manufacturer = serializers.UUIDField(required=False)
    category = serializers.UUIDField(required=False)
    tracking_mode = serializers.ChoiceField(choices=TrackingMode.values, required=False)

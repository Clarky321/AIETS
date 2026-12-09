from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet, Value
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.audit.models import Action
from apps.audit.services import record
from apps.organizations.access import Permission, membership_for

from .models import CatalogEntry, Category, ItemModel, ItemType, Location, Manufacturer

REFERENCES: dict[type[CatalogEntry], dict[str, type[CatalogEntry]]] = {
    Location: {"parent": Location},
    Category: {"parent": Category},
    ItemType: {"category": Category},
    Manufacturer: {},
    ItemModel: {"item_type": ItemType, "manufacturer": Manufacturer},
}

EDITABLE_FIELDS: dict[type[CatalogEntry], set[str]] = {
    Location: {"name", "code", "kind", "can_store", "parent_id"},
    Category: {"name", "code", "parent_id"},
    ItemType: {"name", "code", "category_id"},
    Manufacturer: {"name"},
    ItemModel: {
        "name",
        "item_type_id",
        "manufacturer_id",
        "sku",
        "model_no",
        "tracking_mode",
        "description",
    },
}

UNIQUE_FIELD: dict[type[CatalogEntry], str] = {
    Location: "code",
    Category: "code",
    ItemType: "code",
    Manufacturer: "name",
    ItemModel: "sku",
}

AUDIT_KIND = {
    Location: "location",
    Category: "category",
    ItemType: "item_type",
    Manufacturer: "manufacturer",
    ItemModel: "item_model",
}


def scoped[M: CatalogEntry](model: type[M], org_id: UUID) -> QuerySet[M]:
    return model._default_manager.filter(organization_id=org_id)


def validate_changes(
    model: type[CatalogEntry],
    org_id: UUID,
    values: dict[str, object],
    entry_id: UUID | None,
) -> None:
    unexpected = values.keys() - EDITABLE_FIELDS[model]
    if unexpected:
        raise ValidationError({field: "Unexpected field." for field in unexpected})

    key = UNIQUE_FIELD[model]
    if isinstance(value := values.get(key), str):
        entries = scoped(model, org_id)
        if entry_id is not None:
            entries = entries.exclude(pk=entry_id)
        if model is Manufacturer:
            value = " ".join(value.split())
            values[key] = value
            entries = entries.alias(normalized_name=Lower("name")).filter(
                normalized_name=Lower(Value(value))
            )
        else:
            entries = entries.filter(**{key: value})
        if entries.exists():
            raise ValidationError({key: "This value is already in use in this organization."})

    for field, target in REFERENCES[model].items():
        value = values.get(f"{field}_id")
        if value is None:
            continue
        targets = scoped(target, org_id)
        if (
            not isinstance(value, UUID)
            or not targets.filter(pk=value, archived_at__isnull=True).exists()
        ):
            raise ValidationError({field: "Select an active entry in this organization."})
        if field == "parent" and entry_id is not None:
            prevent_cycle(targets, entry_id, value)


def prevent_cycle(entries: QuerySet[CatalogEntry], entry_id: UUID, parent_id: UUID) -> None:
    visited = {entry_id}
    parent_field = "parent_id"
    cursor = parent_id
    while cursor is not None:
        if cursor in visited:
            raise ValidationError({"parent": "A hierarchy cannot contain cycles."})
        visited.add(cursor)
        cursor = entries.values_list(parent_field, flat=True).get(pk=cursor)


@transaction.atomic
def create_entry[M: CatalogEntry](
    actor: User, org_id: UUID, model: type[M], values: dict[str, object]
) -> M:
    context = membership_for(actor, org_id, Permission.CATALOG_WRITE, lock=True)
    validate_changes(model, org_id, values, None)
    entry = model._default_manager.create(organization=context.organization, **values)
    record(
        Action.CATALOG_CREATED,
        actor=actor,
        organization=context.organization,
        target_id=entry.id,
        metadata={"kind": AUDIT_KIND[model]},
    )
    return entry


@transaction.atomic
def change_entry[M: CatalogEntry](
    actor: User, org_id: UUID, model: type[M], entry_id: UUID, values: dict[str, object]
) -> M:
    context = membership_for(actor, org_id, Permission.CATALOG_WRITE, lock=True)
    entry = get_object_or_404(scoped(model, org_id), pk=entry_id, archived_at__isnull=True)
    validate_changes(model, org_id, values, entry_id)
    changed = {field: value for field, value in values.items() if getattr(entry, field) != value}
    if changed:
        for field, value in changed.items():
            setattr(entry, field, value)
        entry.save(update_fields=changed.keys())
        record(
            Action.CATALOG_CHANGED,
            actor=actor,
            organization=context.organization,
            target_id=entry.id,
            metadata={"kind": AUDIT_KIND[model]},
        )
    return entry


@transaction.atomic
def archive_entry[M: CatalogEntry](actor: User, org_id: UUID, model: type[M], entry_id: UUID) -> M:
    context = membership_for(actor, org_id, Permission.CATALOG_WRITE, lock=True)
    entry = get_object_or_404(scoped(model, org_id), pk=entry_id)
    if entry.archived_at is not None:
        return entry
    for dependent, references in REFERENCES.items():
        for field, target in references.items():
            if (
                target is model
                and scoped(dependent, org_id)
                .filter(archived_at__isnull=True, **{f"{field}_id": entry_id})
                .exists()
            ):
                raise ValidationError({"detail": "Archive or move active dependent entries first."})
    entry.archived_at = timezone.now()
    entry.save(update_fields=["archived_at"])
    record(
        Action.CATALOG_ARCHIVED,
        actor=actor,
        organization=context.organization,
        target_id=entry.id,
        metadata={"kind": AUDIT_KIND[model]},
    )
    return entry

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import Barrier

import pytest
from django.db import IntegrityError, close_old_connections, transaction
from django.test import Client
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.audit.models import Action, AuditEvent
from apps.catalog import services
from apps.catalog.models import CatalogEntry, Category, ItemModel, ItemType, Location, Manufacturer
from apps.organizations.models import Membership, Organization, Role

JSON = "application/json"


@dataclass
class Sample:
    location: Location
    category: Category
    item_type: ItemType
    manufacturer: Manufacturer
    model: ItemModel


@dataclass
class Context:
    a: Organization
    b: Organization
    admin: Client
    both: Client
    viewer: Client
    auditor: Client
    outside: Client
    platform: Client
    dual_membership: Membership
    left: Sample
    right: Sample


def sample(org: Organization, label: str) -> Sample:
    location = Location.objects.create(
        organization=org, name=f"{label} warehouse", code="WH", kind="warehouse", can_store=True
    )
    category = Category.objects.create(organization=org, name=f"{label} category", code="C")
    item_type = ItemType.objects.create(
        organization=org, name=f"{label} type", code="T", category=category
    )
    manufacturer = Manufacturer.objects.create(organization=org, name=f"{label} manufacturer")
    model = ItemModel.objects.create(
        organization=org,
        name=f"{label} device",
        sku="DEVICE-01",
        tracking_mode="SERIALIZED",
        item_type=item_type,
        manufacturer=manufacturer,
    )
    return Sample(location, category, item_type, manufacturer, model)


def client_for(user: User, *, csrf: bool = False) -> Client:
    client = Client(enforce_csrf_checks=csrf)
    client.force_login(user)
    return client


@pytest.fixture
def scope(db: None) -> Context:
    a = Organization.objects.create(slug="m2-a", name="A")
    b = Organization.objects.create(slug="m2-b", name="B")
    admin, dual, viewer, auditor, outside = [
        User.objects.create_user(username=name)
        for name in ("m2-admin", "m2-dual", "m2-viewer", "m2-auditor", "m2-other")
    ]
    platform = User.objects.create_user(username="m2-platform", is_platform_admin=True)
    for org, user, role in (
        (a, admin, Role.ORG_ADMIN),
        (a, dual, Role.OPERATOR),
        (b, outside, Role.ORG_ADMIN),
        (a, viewer, Role.VIEWER),
        (a, auditor, Role.AUDITOR),
    ):
        Membership.objects.create(organization=org, user=user, role=role)
    dual_membership = Membership.objects.create(organization=b, user=dual, role=Role.OPERATOR)
    return Context(
        a,
        b,
        client_for(admin),
        client_for(dual),
        client_for(viewer),
        client_for(auditor),
        client_for(outside),
        client_for(platform),
        dual_membership,
        sample(a, "Alpha"),
        sample(b, "Beta"),
    )


def endpoint(org: Organization, collection: str, entry: CatalogEntry | None = None) -> str:
    root = f"/api/v1/organizations/{org.id}/{collection}"
    return f"{root}/{entry.id}" if entry else root


@pytest.mark.parametrize(
    ("collection", "attribute"),
    [
        ("locations", "location"),
        ("categories", "category"),
        ("item-types", "item_type"),
        ("manufacturers", "manufacturer"),
        ("item-models", "model"),
    ],
)
def test_each_catalog_endpoint_is_scoped(scope: Context, collection: str, attribute: str) -> None:
    root = endpoint(scope.a, collection)
    own: CatalogEntry = getattr(scope.left, attribute)
    foreign: CatalogEntry = getattr(scope.right, attribute)
    foreign_url = endpoint(scope.a, collection, foreign)
    payload = {"name": "Changed foreign name"}

    result = scope.admin.get(root, {"search": "Alpha", "page_size": "1"})
    assert result.status_code == 200 and result.headers["Cache-Control"] == "no-store"
    assert result.json()["count"] == 1
    assert result.json()["results"][0]["id"] == str(own.id)
    assert scope.admin.get(root, {"search": "Beta"}).json()["count"] == 0
    assert scope.admin.get(foreign_url).status_code == 404
    assert scope.both.get(endpoint(scope.b, collection, foreign)).status_code == 200
    assert scope.outside.get(root).status_code == 404
    assert scope.platform.get(root).status_code == 404
    assert scope.both.patch(foreign_url, payload, content_type=JSON).status_code == 404
    assert scope.both.post(f"{foreign_url}/archive").status_code == 404
    assert (
        scope.both.post(
            root, {"organization": str(scope.b.id), **payload}, content_type=JSON
        ).status_code
        == 400
    )
    for read_only in (scope.viewer, scope.auditor):
        assert read_only.get(endpoint(scope.a, collection, own)).status_code == 200
        assert read_only.post(root, payload, content_type=JSON).status_code == 403
        assert (
            read_only.patch(
                endpoint(scope.a, collection, own), payload, content_type=JSON
            ).status_code
            == 403
        )
        assert read_only.post(f"{endpoint(scope.a, collection, own)}/archive").status_code == 403

    scope.dual_membership.is_active = False
    scope.dual_membership.save(update_fields=["is_active"])
    assert scope.both.get(endpoint(scope.b, collection)).status_code == 404
    assert scope.both.get(endpoint(scope.b, collection, foreign)).status_code == 404
    assert scope.both.get(root).status_code == 200


def test_location_and_category_trees_reject_cycles_and_keep_archived_rows(scope: Context) -> None:
    for collection, parent, fields in (
        ("locations", scope.left.location, {"kind": "bin", "can_store": True}),
        ("categories", scope.left.category, {}),
    ):
        root = endpoint(scope.a, collection)
        parent_url = endpoint(scope.a, collection, parent)
        child = scope.admin.post(
            root,
            {
                "name": "Nested entry",
                "code": "NESTED",
                "parent": str(parent.id),
                **fields,
            },
            content_type=JSON,
        )
        assert child.status_code == 201, child.content
        child_id = child.json()["id"]
        assert child.json()["parent_name"] == parent.name
        assert scope.admin.get(root, {"roots": True}).json()["count"] == 1
        assert (
            scope.admin.get(root, {"parent": str(parent.id)}).json()["results"][0]["id"] == child_id
        )
        for invalid_parent in (child_id, str(parent.id)):
            response = scope.admin.patch(parent_url, {"parent": invalid_parent}, content_type=JSON)
            assert response.status_code == 400 and "parent" in response.json()
        assert scope.admin.post(f"{parent_url}/archive").status_code == 400
        archive_url = f"{root}/{child_id}/archive"
        archive = scope.admin.post(archive_url)
        assert archive.status_code == 200 and archive.json()["archived_at"]
        assert scope.admin.post(archive_url).json()["archived_at"] == archive.json()["archived_at"]
        assert scope.admin.get(root, {"state": "archived"}).json()["count"] == 1
        assert scope.admin.get(root, {"parent": str(parent.id)}).json()["count"] == 0
        assert scope.admin.get(f"{root}/{child_id}").status_code == 200
        assert (
            scope.admin.patch(
                f"{root}/{child_id}", {"name": "No edit"}, content_type=JSON
            ).status_code
            == 404
        )
        assert (
            scope.admin.post(
                root,
                {
                    "name": "Attached to archive",
                    "code": "NEW",
                    "parent": child_id,
                    **fields,
                },
                content_type=JSON,
            ).status_code
            == 400
        )
        assert (
            AuditEvent.objects.filter(target_id=child_id, action=Action.CATALOG_ARCHIVED).count()
            == 1
        )
    assert (
        scope.admin.get(
            endpoint(scope.a, "locations"), {"kind": "warehouse", "can_store": "false"}
        ).json()["count"]
        == 0
    )


def test_model_modes_sku_filters_stable_order_and_page_limits(scope: Context) -> None:
    root = endpoint(scope.a, "item-models")
    payload = {
        "name": "Cartridge",
        "sku": "CF259A",
        "item_type": str(scope.left.item_type.id),
        "manufacturer": str(scope.left.manufacturer.id),
        "tracking_mode": "QUANTITY",
        "model_no": "OEM-59",
        "description": "Synthetic catalog description",
    }
    created = scope.both.post(root, payload, content_type=JSON)
    assert created.status_code == 201, created.content
    assert created.json()["unit"] == "piece" and created.json()["tracking_mode"] == "QUANTITY"
    assert created.json()["category_name"] == scope.left.category.name
    assert scope.admin.post(root, payload, content_type=JSON).status_code == 400
    assert scope.admin.post(root, {**payload, "unit": "kg"}, content_type=JSON).status_code == 400
    assert (
        scope.admin.post(
            root, {**payload, "tracking_mode": "WEIGHT"}, content_type=JSON
        ).status_code
        == 400
    )
    page = scope.admin.get(root, {"ordering": "-sku", "page_size": "1"}).json()
    assert page["count"] == 2 and page["next"] and page["results"][0]["sku"] == "DEVICE-01"
    page = scope.admin.get(root, {"ordering": "-sku", "page_size": "1", "page": "2"}).json()
    assert page["previous"] and page["results"][0]["sku"] == payload["sku"]
    assert scope.admin.get(root, {"ordering": "organization_id"}).status_code == 400
    assert scope.admin.get(root, {"page_size": 101}).status_code == 400
    filters = {
        "category": str(scope.left.category.id),
        "manufacturer": str(scope.left.manufacturer.id),
        "tracking_mode": "QUANTITY",
        "search": "oem-59",
    }
    assert scope.admin.get(root, filters).json()["results"][0]["id"] == created.json()["id"]
    url = f"{root}/{created.json()['id']}"
    updated = scope.admin.patch(
        url, {"tracking_mode": "SERIALIZED", "manufacturer": None}, content_type=JSON
    )
    assert updated.status_code == 200 and updated.json()["tracking_mode"] == "SERIALIZED"
    assert updated.json()["manufacturer_name"] is None
    assert scope.admin.get(root, filters).json()["count"] == 0


def test_cross_organization_references_and_relation_filters_are_rejected(scope: Context) -> None:
    for collection, row, field, foreign in (
        ("locations", scope.left.location, "parent", scope.right.location),
        ("categories", scope.left.category, "parent", scope.right.category),
        ("item-types", scope.left.item_type, "category", scope.right.category),
        ("item-models", scope.left.model, "item_type", scope.right.item_type),
        ("item-models", scope.left.model, "manufacturer", scope.right.manufacturer),
    ):
        rejected = scope.both.patch(
            endpoint(scope.a, collection, row), {field: str(foreign.id)}, content_type=JSON
        )
        assert rejected.status_code == 400 and field in rejected.json()
        assert (
            scope.both.get(endpoint(scope.a, collection), {field: str(foreign.id)}).status_code
            == 404
        )
        with pytest.raises(IntegrityError), transaction.atomic():
            type(row)._default_manager.filter(pk=row.id).update(**{f"{field}_id": foreign.id})
    assert (
        scope.admin.get(
            endpoint(scope.a, "item-models"), {"category": str(scope.right.category.id)}
        ).status_code
        == 404
    )


def test_archive_dependencies_normalization_csrf_and_audit(scope: Context) -> None:
    assert (
        scope.admin.post(
            f"{endpoint(scope.a, 'categories', scope.left.category)}/archive"
        ).status_code
        == 400
    )
    assert (
        scope.admin.post(
            f"{endpoint(scope.a, 'item-types', scope.left.item_type)}/archive"
        ).status_code
        == 400
    )
    maker = endpoint(scope.a, "manufacturers", scope.left.manufacturer)
    assert scope.admin.post(f"{maker}/archive").status_code == 400
    account = User.objects.get(username="m2-admin")
    secured = client_for(account, csrf=True)
    url = f"{endpoint(scope.a, 'item-models', scope.left.model)}/archive"
    assert secured.post(url).status_code == 403
    token = secured.get("/api/v1/auth/csrf").json()["csrf_token"]
    assert secured.post(url, HTTP_X_CSRFTOKEN=token).status_code == 200
    assert scope.admin.post(f"{maker}/archive").status_code == 200
    root = endpoint(scope.a, "manufacturers")
    assert (
        scope.admin.post(root, {"name": " ALPHA   MANUFACTURER "}, content_type=JSON).status_code
        == 400
    )
    created = scope.admin.post(root, {"name": " Other   Maker "}, content_type=JSON)
    assert created.status_code == 201 and created.json()["name"] == "Other Maker"
    event = AuditEvent.objects.get(action=Action.CATALOG_CREATED, target_id=created.json()["id"])
    assert event.actor_id == account.id and event.organization_id == scope.a.id
    assert event.metadata == {"kind": "manufacturer"}


@pytest.mark.django_db(transaction=True)
def test_competing_tree_changes_leave_at_most_one_parent_link() -> None:
    org = Organization.objects.create(slug="m2-race", name="Race")
    owner = User.objects.create_user(username="m2-race-owner")
    Membership.objects.create(organization=org, user=owner, role=Role.ORG_ADMIN)
    parent = Category.objects.create(organization=org, name="Parent", code="A")
    other = Category.objects.create(organization=org, name="Other", code="B")

    def move(left: Category, right: Category) -> CatalogEntry:
        return services.change_entry(owner, org.id, Category, left.id, {"parent_id": right.id})

    outcomes = race(lambda: move(parent, other), lambda: move(other, parent))
    assert outcomes.count(True) == outcomes.count(False) == 1
    assert Category.objects.filter(organization=org, parent__isnull=False).count() == 1


@pytest.mark.django_db(transaction=True)
def test_competing_archive_and_new_reference_leave_no_active_invalid_links() -> None:
    org = Organization.objects.create(slug="m2-archive-race", name="Race")
    owner = User.objects.create_user(username="m2-archive-owner")
    Membership.objects.create(organization=org, user=owner, role=Role.OPERATOR)
    category = Category.objects.create(organization=org, name="Category", code="A")
    outcomes = race(
        lambda: services.archive_entry(owner, org.id, Category, category.id),
        lambda: services.create_entry(
            owner, org.id, ItemType, {"name": "Type", "code": "B", "category_id": category.id}
        ),
    )
    assert outcomes.count(True) == outcomes.count(False) == 1
    category.refresh_from_db()
    assert ItemType.objects.filter(category=category).exists() == (category.archived_at is None)


def race(*commands: Callable[[], CatalogEntry]) -> list[bool]:
    start = Barrier(len(commands))

    def run(command: Callable[[], CatalogEntry]) -> bool:
        close_old_connections()
        try:
            start.wait(timeout=5)
            command()
        except ValidationError:
            return False
        finally:
            close_old_connections()
        return True

    with ThreadPoolExecutor(max_workers=len(commands)) as pool:
        return list(pool.map(run, commands))

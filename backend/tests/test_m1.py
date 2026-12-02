from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from io import StringIO
from secrets import token_urlsafe
from threading import Barrier

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, close_old_connections, transaction
from django.test import Client
from rest_framework.exceptions import NotFound

from apps.accounts.models import User
from apps.audit.models import Action, AuditEvent
from apps.organizations.models import Membership, Organization, Role
from apps.organizations.services import change_membership
from apps.people.models import Department, Employee

AUTH = "/api/v1/auth"
ORGS = "/api/v1/organizations"
PLATFORM = "/api/v1/platform/organizations"
JSON = "application/json"


@dataclass
class Fixture:
    a: Organization
    b: Organization
    admin: User
    b_user: User
    both: User
    viewer: User
    auditor: User
    platform: User
    b_department: Department
    a_employee: Employee
    b_employee: Employee


@pytest.fixture
def seed(db: None) -> Fixture:
    a = Organization.objects.create(slug="test-a", name="Test A")
    b = Organization.objects.create(slug="test-b", name="Test B")
    admin, b_user, both, viewer, auditor = [
        User.objects.create_user(username=label)
        for label in ("qa-admin", "qa-b", "qa-both", "qa-viewer", "qa-auditor")
    ]
    platform = User.objects.create_user(username="qa-platform", is_platform_admin=True)
    for org, user, role in (
        (a, admin, Role.ORG_ADMIN),
        (b, b_user, Role.ORG_ADMIN),
        (a, both, Role.OPERATOR),
        (b, both, Role.OPERATOR),
        (a, viewer, Role.VIEWER),
        (a, auditor, Role.AUDITOR),
    ):
        Membership.objects.create(organization=org, user=user, role=role)
    b_department = Department.objects.create(organization=b, code="TST", name="Team B")
    a_employee = Employee.objects.create(organization=a, display_name="Synthetic One")
    b_employee = Employee.objects.create(
        organization=b, display_name="Synthetic Foreign", department=b_department
    )
    return Fixture(
        a, b, admin, b_user, both, viewer, auditor, platform, b_department, a_employee, b_employee
    )


def session(user: User, *, verify_csrf: bool = False) -> Client:
    client = Client(enforce_csrf_checks=verify_csrf)
    client.force_login(user)
    return client


def csrf(client: Client) -> str:
    response = client.get(f"{AUTH}/csrf")
    assert response.status_code == 200 and response.headers["Cache-Control"] == "no-store"
    token: str = response.json()["csrf_token"]
    return token


@pytest.mark.django_db
def test_login_logout_csrf_session_and_audit() -> None:
    client = Client(enforce_csrf_checks=True)
    password = token_urlsafe(24)
    user = User.objects.create_user(username="qa-login", password=password)
    data = {"username": user.username, "password": password}

    assert client.get(f"{AUTH}/me").status_code == 403
    assert client.post(f"{AUTH}/login", data, content_type=JSON).status_code == 403
    token = csrf(client)
    assert client.cookies["csrftoken"]["httponly"]
    headers = {"X-CSRFToken": token}
    assert (
        client.post(
            f"{AUTH}/login",
            data,
            content_type=JSON,
            HTTP_ORIGIN="https://other.invalid",
            headers=headers,
        ).status_code
        == 403
    )
    response = client.post(f"{AUTH}/login", data, content_type=JSON, headers=headers)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert client.cookies["sessionid"]["httponly"]
    assert client.get(f"{AUTH}/me").json() == {
        "id": str(user.id),
        "username": "qa-login",
        "is_platform_admin": False,
    }
    assert client.post(f"{AUTH}/logout", {}, content_type=JSON, headers=headers).status_code == 403
    assert (
        client.post(
            f"{AUTH}/logout", {}, content_type=JSON, HTTP_X_CSRFTOKEN=csrf(client)
        ).status_code
        == 204
    )
    assert client.get(f"{AUTH}/me").status_code == 403
    assert set(AuditEvent.objects.values_list("action", flat=True)) == {Action.LOGIN, Action.LOGOUT}


@pytest.mark.django_db
def test_bad_password_and_disabled_account_return_same_error_and_minimal_audit() -> None:
    client = Client(enforce_csrf_checks=True)
    password = token_urlsafe(24)
    User.objects.create_user(username="qa-disabled", password=password, is_active=False)
    headers = {"X-CSRFToken": csrf(client)}

    def attempt(username: str) -> object:
        result = client.post(
            f"{AUTH}/login",
            dict(username=username, password=password),
            content_type=JSON,
            headers=headers,
        )
        assert result.status_code == 400
        return result.json()

    assert attempt("qa-unknown") == attempt("qa-disabled")
    assert (
        AuditEvent.objects.filter(action=Action.LOGIN_FAILED, actor=None, metadata={}).count() == 2
    )


def test_organization_scope_and_platform_separation(seed: Fixture) -> None:
    client = session(seed.admin)
    assert [item["organization"]["id"] for item in client.get(ORGS).json()] == [str(seed.a.id)]
    assert client.get(f"{ORGS}/{seed.b.id}").status_code == 404
    assert client.get(f"{ORGS}/{seed.b.id}/employees").status_code == 404
    assert client.get(PLATFORM).status_code == 403
    platform = session(seed.platform)
    assert platform.get(ORGS).json() == []
    assert platform.get(f"{ORGS}/{seed.a.id}/employees").status_code == 404
    assert len(platform.get(PLATFORM).json()) == 2


def test_platform_creation_archival_and_audit_are_transactional(seed: Fixture) -> None:
    platform, admin = session(seed.platform), session(seed.admin)
    data = dict(
        slug="test-four",
        name="Fourth organization",
        timezone="UTC",
        initial_admin_username=seed.admin.username,
    )
    assert admin.post(PLATFORM, data, content_type=JSON).status_code == 403
    response = platform.post(PLATFORM, data, content_type=JSON)
    assert response.status_code == 201
    org_id = response.json()["id"]
    assert admin.get(f"{ORGS}/{org_id}").json()["role"] == "org_admin"
    assert platform.post(PLATFORM, data, content_type=JSON).status_code == 400
    assert (
        platform.post(
            PLATFORM, {**data, "slug": "bad-zone", "timezone": "Not/AZone"}, content_type=JSON
        ).status_code
        == 400
    )
    assert platform.post(f"{PLATFORM}/{org_id}/archive", content_type=JSON).status_code == 200
    assert admin.get(f"{ORGS}/{org_id}").status_code == 404
    assert Membership.objects.filter(organization_id=org_id).exists()
    assert AuditEvent.objects.filter(action=Action.ORGANIZATION_ARCHIVED, target_id=org_id).exists()


def test_member_scope_and_revocation_in_existing_session(seed: Fixture) -> None:
    admin, both = session(seed.admin), session(seed.both)
    a = f"{ORGS}/{seed.a.id}"
    b = f"{ORGS}/{seed.b.id}"
    member = Membership.objects.get(organization=seed.a, user=seed.both)
    foreign = Membership.objects.get(organization=seed.b, user=seed.both)
    assert both.get(f"{a}/employees").status_code == both.get(f"{b}/employees").status_code == 200
    assert admin.get(f"{a}/memberships/{foreign.id}").status_code == 404
    assert (
        admin.patch(
            f"{a}/memberships/{foreign.id}", {"is_active": False}, content_type=JSON
        ).status_code
        == 404
    )
    assert session(seed.viewer).get(f"{a}/memberships").status_code == 403
    assert (
        admin.patch(
            f"{a}/memberships/{member.id}", {"is_active": False}, content_type=JSON
        ).status_code
        == 200
    )
    assert both.get(f"{a}/employees").status_code == 404
    assert both.get(f"{b}/employees").status_code == 200
    assert AuditEvent.objects.get(action=Action.MEMBERSHIP_CHANGED).metadata["is_active"] is False


def test_last_admin_self_role_and_platform_escalation(seed: Fixture) -> None:
    admin = session(seed.admin)
    base = f"{ORGS}/{seed.a.id}/memberships"
    member = Membership.objects.get(organization=seed.a, user=seed.admin)
    assert (
        admin.patch(f"{base}/{member.id}", {"is_active": False}, content_type=JSON).status_code
        == 400
    )
    assert (
        admin.patch(f"{base}/{member.id}", {"role": "viewer"}, content_type=JSON).status_code == 403
    )
    assert (
        admin.post(
            base, {"username": seed.b_user.username, "role": "platform_admin"}, content_type=JSON
        ).status_code
        == 400
    )
    assert (
        admin.post(
            base,
            {"username": seed.b_user.username, "role": "viewer", "is_platform_admin": True},
            content_type=JSON,
        ).status_code
        == 400
    )
    assert (
        admin.post(
            base, {"username": seed.b_user.username, "role": "org_admin"}, content_type=JSON
        ).status_code
        == 201
    )
    assert (
        admin.patch(f"{base}/{member.id}", {"is_active": False}, content_type=JSON).status_code
        == 200
    )


def test_people_search_counts_detail_and_relations_remain_scoped(seed: Fixture) -> None:
    a = f"{ORGS}/{seed.a.id}"
    both = session(seed.both)
    response = both.get(f"{a}/employees", {"search": "Synthetic", "page_size": "1"})
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["id"] == str(seed.a_employee.id)
    assert not response.json()["next"]
    assert both.get(f"{a}/employees/{seed.b_employee.id}").status_code == 404
    assert both.get(f"{a}/employees", {"department": str(seed.b_department.id)}).status_code == 404
    assert (
        both.post(
            f"{a}/employees",
            {"display_name": "Synthetic Cross", "department": str(seed.b_department.id)},
            content_type=JSON,
        ).status_code
        == 400
    )
    assert (
        both.patch(
            f"{a}/employees/{seed.a_employee.id}",
            {"organization": str(seed.b.id)},
            content_type=JSON,
        ).status_code
        == 400
    )
    assert (
        both.post(
            f"{a}/departments",
            {"code": "TEST", "name": "Cross", "parent": str(seed.b_department.id)},
            content_type=JSON,
        ).status_code
        == 400
    )


@pytest.mark.parametrize("role", ["viewer", "auditor"])
def test_read_only_roles_cannot_write_people(seed: Fixture, role: str) -> None:
    client = session(seed.viewer if role == "viewer" else seed.auditor)
    a = f"{ORGS}/{seed.a.id}"
    assert client.get(f"{a}/employees/{seed.a_employee.id}").status_code == 200
    assert (
        client.post(f"{a}/employees", {"display_name": "Denied"}, content_type=JSON).status_code
        == 403
    )
    assert (
        client.patch(
            f"{a}/employees/{seed.a_employee.id}", {"is_active": False}, content_type=JSON
        ).status_code
        == 403
    )
    assert client.get(f"{a}/audit-events").status_code == (200 if role == "auditor" else 403)


def test_authenticated_writes_require_csrf_and_record_no_personal_values(seed: Fixture) -> None:
    a = f"{ORGS}/{seed.a.id}"
    client = session(seed.admin, verify_csrf=True)
    person = {"display_name": "Synthetic Person", "email": "qa@example.invalid"}
    assert client.post(f"{a}/employees", person, content_type=JSON).status_code == 403
    headers = {"X-CSRFToken": csrf(client)}
    created = client.post(f"{a}/employees", person, content_type=JSON, headers=headers)
    assert created.status_code == 201
    row_id = created.json()["id"]
    assert not User.objects.filter(username="Synthetic Person").exists()
    assert (
        client.patch(
            f"{a}/employees/{row_id}", {"is_active": False}, content_type=JSON, headers=headers
        ).status_code
        == 200
    )
    assert Employee.objects.filter(pk=row_id, is_active=False).exists()
    assert client.get(f"{a}/employees").json()["count"] == 1
    events = client.get(f"{a}/audit-events")
    assert "qa@example.invalid" not in str(events.json())
    assert events.json()["count"] == 2
    assert client.delete(f"{a}/audit-events", headers=headers).status_code == 405


def test_department_tree_archive_and_nullable_employee_code(seed: Fixture) -> None:
    a = f"{ORGS}/{seed.a.id}"
    client = session(seed.both)
    parent = Department.objects.create(organization=seed.a, code="PAR", name="Parent")
    child = Department.objects.create(organization=seed.a, code="CH", name="Child", parent=parent)
    assert (
        client.patch(
            f"{a}/departments/{parent.id}", {"parent": str(child.id)}, content_type=JSON
        ).status_code
        == 400
    )
    assert client.post(f"{a}/departments/{parent.id}/archive", content_type=JSON).status_code == 400
    for _ in range(2):
        result = client.post(
            f"{a}/employees",
            {"display_name": "No code", "department": str(child.id)},
            content_type=JSON,
        )
        assert result.status_code == 201
    assert client.post(f"{a}/departments/{child.id}/archive", content_type=JSON).status_code == 400
    Employee.objects.filter(organization=seed.a, department=child).update(is_active=False)
    assert client.post(f"{a}/departments/{child.id}/archive", content_type=JSON).status_code == 200
    assert client.post(f"{a}/departments/{parent.id}/archive", content_type=JSON).status_code == 200
    assert client.get(f"{a}/departments", {"state": "inactive"}).json()["count"] == 2


def test_postgresql_rejects_cross_org_foreign_keys(seed: Fixture) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Employee.objects.create(
            organization=seed.a, display_name="Invalid", department=seed.b_department
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        Department.objects.create(
            organization=seed.a, name="Invalid", code="X", parent=seed.b_department
        )


@pytest.mark.django_db(transaction=True)
def test_concurrent_admin_revocation_preserves_an_active_admin() -> None:
    org = Organization.objects.create(slug="race", name="Race fixture")
    actors = [User.objects.create_user(username=name) for name in ("qa-aa", "qa-bb")]
    members = [
        Membership.objects.create(organization=org, user=user, role=Role.ORG_ADMIN)
        for user in actors
    ]
    barrier = Barrier(2)

    def revoke(position: int) -> str:
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            change_membership(actors[position], org.id, members[1 - position].id, is_active=False)
        except NotFound:
            return "revoked"
        finally:
            close_old_connections()
        return "updated"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(revoke, (0, 1))) == ["revoked", "updated"]
    assert (
        Membership.objects.filter(organization=org, is_active=True, role=Role.ORG_ADMIN).count()
        == 1
    )


@pytest.mark.django_db
def test_bootstrap_does_not_promote_existing_and_demo_is_repeatable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    password = token_urlsafe(24)
    User.objects.create_user(username="qa-existing")
    monkeypatch.setattr("sys.stdin", StringIO(password + "\n"))
    with pytest.raises(CommandError, match="already exists"):
        call_command(
            "bootstrap_platform_admin", "qa-existing", password_stdin=True, stdout=StringIO()
        )
    assert not User.objects.get(username="qa-existing").is_platform_admin
    call_command("bootstrap_platform_admin", "qa-bootstrap", password_stdin=True, stdout=StringIO())
    call_command("bootstrap_platform_admin", "qa-bootstrap", password_stdin=True, stdout=StringIO())
    created = User.objects.get(username="qa-bootstrap")
    assert (
        created.is_platform_admin and not created.is_superuser and created.check_password(password)
    )
    with pytest.raises(CommandError, match="disabled"):
        call_command("seed_demo", stdout=StringIO())
    monkeypatch.setenv("AIETS_ALLOW_DEMO_DATA", "1")
    for _ in range(2):
        call_command("seed_demo", admin_username=created.username, stdout=StringIO())
    assert Organization.objects.count() == 3
    assert Employee.objects.count() == 6 and Department.objects.count() == 3
    assert Membership.objects.filter(user=created).count() == 3

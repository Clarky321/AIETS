from typing import NotRequired, TypedDict, Unpack
from uuid import UUID

from django.db import transaction
from django.db.models import Model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.audit.models import Action
from apps.audit.services import record
from apps.organizations.access import Permission, membership_for

from .models import Department, Employee


class DepartmentChanges(TypedDict, total=False):
    code: str
    name: str
    parent: UUID | None


class NewEmployeeFields(TypedDict):
    display_name: str
    employee_code: NotRequired[str | None]
    department: NotRequired[UUID | None]
    email: NotRequired[str]
    work_contact: NotRequired[str]


class EmployeeChanges(TypedDict, total=False):
    display_name: str
    employee_code: str | None
    department: UUID | None
    email: str
    work_contact: str
    is_active: bool


def department_ref(org_id: UUID, department_id: UUID | None, field: str) -> Department | None:
    if department_id is None:
        return None
    department = Department.objects.filter(
        organization_id=org_id, pk=department_id, archived_at__isnull=True
    ).first()
    if department is None:
        raise ValidationError({field: "Select an active department in this organization."})
    return department


def save_changes(row: Model, fields: dict[str, object]) -> bool:
    changed = []
    for field, value in fields.items():
        if getattr(row, field) != value:
            setattr(row, field, value)
            changed.append(field)
    if changed:
        row.save(update_fields=changed)
    return bool(changed)


@transaction.atomic
def create_department(
    actor: User, org_id: UUID, *, code: str, name: str, parent: UUID | None = None
) -> Department:
    context = membership_for(actor, org_id, Permission.PEOPLE_WRITE, lock=True)
    if Department.objects.filter(organization_id=org_id, code=code).exists():
        raise ValidationError({"code": "This department code is already in use."})
    row = Department.objects.create(
        organization=context.organization,
        code=code,
        name=name,
        parent=department_ref(org_id, parent, "parent"),
    )
    record(
        Action.DEPARTMENT_CREATED, actor=actor, organization=context.organization, target_id=row.id
    )
    return row


@transaction.atomic
def change_department(
    actor: User, org_id: UUID, department_id: UUID, **changes: Unpack[DepartmentChanges]
) -> Department:
    context = membership_for(actor, org_id, Permission.PEOPLE_WRITE, lock=True)
    rows = Department.objects.filter(organization_id=org_id)
    row = get_object_or_404(rows, pk=department_id, archived_at__isnull=True)
    if "code" in changes and rows.exclude(pk=row.pk).filter(code=changes["code"]).exists():
        raise ValidationError({"code": "This department code is already in use."})
    fields: dict[str, object] = dict(changes)
    if "parent" in changes:
        parent = department_ref(org_id, changes["parent"], "parent")
        cursor = parent
        visited = {row.id}
        while cursor is not None:
            if cursor.id in visited:
                raise ValidationError({"parent": "A department hierarchy cannot contain cycles."})
            visited.add(cursor.id)
            cursor = cursor.parent
        fields["parent"] = parent
    if save_changes(row, fields):
        record(
            Action.DEPARTMENT_CHANGED,
            actor=actor,
            organization=context.organization,
            target_id=row.id,
        )
    return row


@transaction.atomic
def archive_department(actor: User, org_id: UUID, department_id: UUID) -> Department:
    context = membership_for(actor, org_id, Permission.PEOPLE_WRITE, lock=True)
    rows = Department.objects.filter(organization_id=org_id)
    row = get_object_or_404(rows, pk=department_id)
    if row.archived_at is None:
        if (
            rows.filter(parent=row, archived_at__isnull=True).exists()
            or Employee.objects.filter(
                organization_id=org_id, department=row, is_active=True
            ).exists()
        ):
            raise ValidationError({"detail": "Move active child departments and employees first."})
        row.archived_at = timezone.now()
        row.save(update_fields=["archived_at"])
        record(
            Action.DEPARTMENT_ARCHIVED,
            actor=actor,
            organization=context.organization,
            target_id=row.id,
        )
    return row


@transaction.atomic
def create_employee(actor: User, org_id: UUID, **fields: Unpack[NewEmployeeFields]) -> Employee:
    context = membership_for(actor, org_id, Permission.PEOPLE_WRITE, lock=True)
    department = department_ref(org_id, fields.pop("department", None), "department")
    code = fields.get("employee_code")
    if (
        code is not None
        and Employee.objects.filter(organization_id=org_id, employee_code=code).exists()
    ):
        raise ValidationError({"employee_code": "This employee code is already in use."})
    row = Employee.objects.create(
        organization=context.organization, department=department, **fields
    )
    record(
        Action.EMPLOYEE_CREATED, actor=actor, organization=context.organization, target_id=row.id
    )
    return row


@transaction.atomic
def change_employee(
    actor: User, org_id: UUID, employee_id: UUID, **changes: Unpack[EmployeeChanges]
) -> Employee:
    context = membership_for(actor, org_id, Permission.PEOPLE_WRITE, lock=True)
    rows = Employee.objects.filter(organization_id=org_id)
    row = get_object_or_404(rows.select_related("department"), pk=employee_id)
    code = changes.get("employee_code")
    if code is not None and rows.exclude(pk=row.pk).filter(employee_code=code).exists():
        raise ValidationError({"employee_code": "This employee code is already in use."})
    fields: dict[str, object] = dict(changes)
    if "department" in changes:
        fields["department"] = department_ref(org_id, changes["department"], "department")
    elif changes.get("is_active") and row.department and row.department.archived_at is not None:
        raise ValidationError({"department": "Select an active department before reactivation."})
    if save_changes(row, fields):
        record(
            Action.EMPLOYEE_CHANGED,
            actor=actor,
            organization=context.organization,
            target_id=row.id,
            metadata={"is_active": row.is_active},
        )
    return row

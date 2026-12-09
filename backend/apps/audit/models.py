from uuid import uuid4

from django.conf import settings
from django.db import models


class Action(models.TextChoices):
    LOGIN = "login.succeeded", "Login succeeded"
    LOGIN_FAILED = "login.failed", "Login failed"
    LOGOUT = "logout", "Logout"
    ORGANIZATION_CREATED = "organization.created", "Organization created"
    ORGANIZATION_ARCHIVED = "organization.archived", "Organization archived"
    MEMBERSHIP_CREATED = "membership.created", "Membership created"
    MEMBERSHIP_CHANGED = "membership.changed", "Membership changed"
    DEPARTMENT_CREATED = "department.created", "Department created"
    DEPARTMENT_CHANGED = "department.changed", "Department changed"
    DEPARTMENT_ARCHIVED = "department.archived", "Department archived"
    EMPLOYEE_CREATED = "employee.created", "Employee created"
    EMPLOYEE_CHANGED = "employee.changed", "Employee changed"
    CATALOG_CREATED = "catalog.created", "Catalog entry created"
    CATALOG_CHANGED = "catalog.changed", "Catalog entry changed"
    CATALOG_ARCHIVED = "catalog.archived", "Catalog entry archived"


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    request_id = models.UUIDField(default=uuid4, editable=False)
    organization = models.ForeignKey(
        "organizations.Organization", null=True, on_delete=models.PROTECT
    )
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    action = models.CharField(max_length=32, choices=Action.choices)
    target_id = models.UUIDField(null=True)
    occurred_at = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["organization", "-occurred_at", "id"], name="audit_org_time_id"),
        ]

    def __str__(self) -> str:
        return f"{self.action}:{self.id}"

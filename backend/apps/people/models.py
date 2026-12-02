from uuid import uuid4

from django.db import models

from apps.organizations.models import Organization


class Department(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=180)
    parent = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True)
    archived_at = models.DateTimeField(null=True, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["organization", "code"], name="department_org_code"),
            models.UniqueConstraint(fields=["organization", "id"], name="department_org_id"),
        ]
        indexes = [models.Index(fields=["organization", "name", "id"], name="department_org_name")]

    def __str__(self) -> str:
        return self.name


class Employee(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    # NULL allows multiple employees without a code under the partial unique constraint.
    employee_code = models.CharField(max_length=40, null=True, blank=True)  # noqa: DJ001
    display_name = models.CharField(max_length=180)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, null=True, blank=True)
    email = models.EmailField(blank=True)
    work_contact = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "employee_code"],
                condition=models.Q(employee_code__isnull=False),
                name="employee_org_code",
            )
        ]
        indexes = [
            models.Index(fields=["organization", "display_name", "id"], name="employee_org_name")
        ]

    def __str__(self) -> str:
        return self.display_name

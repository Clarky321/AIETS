from rest_framework import serializers

from config.api import StrictInput

from .models import Department, Employee


class DepartmentOutput(serializers.ModelSerializer[Department]):
    class Meta:
        model = Department
        fields = ("id", "code", "name", "parent", "archived_at")


class NewDepartment(StrictInput):
    code = serializers.CharField(max_length=40)
    name = serializers.CharField(max_length=180)
    # DRF collects declared fields before the serializer is bound to a parent.
    parent = serializers.UUIDField(required=False, allow_null=True)  # type: ignore[assignment]


class EditDepartment(NewDepartment):
    code = serializers.CharField(max_length=40, required=False)
    name = serializers.CharField(max_length=180, required=False)


class EmployeeOutput(serializers.ModelSerializer[Employee]):
    department_name = serializers.CharField(source="department.name", allow_null=True)

    class Meta:
        model = Employee
        fields = (
            "id",
            "employee_code",
            "display_name",
            "department",
            "department_name",
            "email",
            "work_contact",
            "is_active",
        )


class NewEmployee(StrictInput):
    display_name = serializers.CharField(max_length=180)
    employee_code = serializers.CharField(max_length=40, required=False, allow_null=True)
    department = serializers.UUIDField(required=False, allow_null=True)
    email = serializers.EmailField(max_length=254, required=False, allow_blank=True)
    work_contact = serializers.CharField(max_length=120, required=False, allow_blank=True)


class EditEmployee(NewEmployee):
    display_name = serializers.CharField(max_length=180, required=False)
    is_active = serializers.BooleanField(required=False)

from uuid import UUID

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response

from apps.organizations.access import Permission, membership_for
from config.api import ListParams, PrivateAPIView, actor, page_response, paged

from . import services
from .models import Department, Employee
from .serializers import (
    DepartmentOutput,
    EditDepartment,
    EditEmployee,
    EmployeeOutput,
    NewDepartment,
    NewEmployee,
)


class DirectoryParams(ListParams):
    state = serializers.ChoiceField(choices=["active", "inactive", "all"], required=False)


class DepartmentsView(PrivateAPIView):
    @extend_schema(
        operation_id="organizations_departments_list",
        parameters=[DirectoryParams],
        responses=paged("DepartmentPage", DepartmentOutput),
    )
    def get(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_READ)
        params = DirectoryParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        query = params.validated_data.get("search", "")
        state = params.validated_data.get("state", "active")
        rows = Department.objects.filter(organization_id=org_id)
        if state != "all":
            rows = rows.filter(archived_at__isnull=state == "active")
        if query:
            rows = rows.filter(Q(code__icontains=query) | Q(name__icontains=query))
        return page_response(request, rows.order_by("name", "id"), DepartmentOutput)

    @extend_schema(request=NewDepartment, responses={201: DepartmentOutput})
    def post(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_WRITE)
        data = NewDepartment(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.create_department(actor(request), org_id, **data.validated_data)
        return Response(DepartmentOutput(row).data, status=status.HTTP_201_CREATED)


class DepartmentView(PrivateAPIView):
    @extend_schema(responses=DepartmentOutput)
    def get(self, request: Request, org_id: UUID, department_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_READ)
        row = get_object_or_404(Department.objects.filter(organization_id=org_id), pk=department_id)
        return Response(DepartmentOutput(row).data)

    @extend_schema(request=EditDepartment, responses=DepartmentOutput)
    def patch(self, request: Request, org_id: UUID, department_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_WRITE)
        data = EditDepartment(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.change_department(
            actor(request), org_id, department_id, **data.validated_data
        )
        return Response(DepartmentOutput(row).data)


class ArchiveDepartmentView(PrivateAPIView):
    @extend_schema(request=None, responses=DepartmentOutput)
    def post(self, request: Request, org_id: UUID, department_id: UUID) -> Response:
        row = services.archive_department(actor(request), org_id, department_id)
        return Response(DepartmentOutput(row).data)


class EmployeeParams(DirectoryParams):
    department = serializers.UUIDField(required=False)


class EmployeesView(PrivateAPIView):
    @extend_schema(
        operation_id="organizations_employees_list",
        parameters=[EmployeeParams],
        responses=paged("EmployeePage", EmployeeOutput),
    )
    def get(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_READ)
        params = EmployeeParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        query = params.validated_data.get("search", "")
        state = params.validated_data.get("state", "active")
        rows = Employee.objects.select_related("department").filter(organization_id=org_id)
        if state != "all":
            rows = rows.filter(is_active=state == "active")
        if department_id := params.validated_data.get("department"):
            get_object_or_404(Department.objects.filter(organization_id=org_id), pk=department_id)
            rows = rows.filter(department_id=department_id)
        if query:
            rows = rows.filter(Q(display_name__icontains=query) | Q(employee_code__icontains=query))
        return page_response(request, rows.order_by("display_name", "id"), EmployeeOutput)

    @extend_schema(request=NewEmployee, responses={201: EmployeeOutput})
    def post(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_WRITE)
        data = NewEmployee(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.create_employee(actor(request), org_id, **data.validated_data)
        return Response(EmployeeOutput(row).data, status=status.HTTP_201_CREATED)


class EmployeeView(PrivateAPIView):
    @extend_schema(responses=EmployeeOutput)
    def get(self, request: Request, org_id: UUID, employee_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_READ)
        row = get_object_or_404(
            Employee.objects.select_related("department").filter(organization_id=org_id),
            pk=employee_id,
        )
        return Response(EmployeeOutput(row).data)

    @extend_schema(request=EditEmployee, responses=EmployeeOutput)
    def patch(self, request: Request, org_id: UUID, employee_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.PEOPLE_WRITE)
        data = EditEmployee(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.change_employee(actor(request), org_id, employee_id, **data.validated_data)
        return Response(EmployeeOutput(row).data)

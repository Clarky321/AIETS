from django.urls import path

from .views import (
    ArchiveDepartmentView,
    DepartmentsView,
    DepartmentView,
    EmployeesView,
    EmployeeView,
)

urlpatterns = [
    path("departments", DepartmentsView.as_view()),
    path("departments/<uuid:department_id>", DepartmentView.as_view()),
    path("departments/<uuid:department_id>/archive", ArchiveDepartmentView.as_view()),
    path("employees", EmployeesView.as_view()),
    path("employees/<uuid:employee_id>", EmployeeView.as_view()),
]

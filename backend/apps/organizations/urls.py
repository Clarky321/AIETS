from django.urls import path

from .views import (
    ArchiveOrganizationView,
    AuditEventsView,
    MembershipsView,
    MembershipView,
    OrganizationsView,
    OrganizationView,
    PlatformOrganizationsView,
)

urlpatterns = [
    path("organizations", OrganizationsView.as_view()),
    path("organizations/<uuid:org_id>", OrganizationView.as_view()),
    path("organizations/<uuid:org_id>/memberships", MembershipsView.as_view()),
    path("organizations/<uuid:org_id>/memberships/<uuid:membership_id>", MembershipView.as_view()),
    path("organizations/<uuid:org_id>/audit-events", AuditEventsView.as_view()),
    path("platform/organizations", PlatformOrganizationsView.as_view()),
    path("platform/organizations/<uuid:org_id>/archive", ArchiveOrganizationView.as_view()),
]

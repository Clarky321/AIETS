from uuid import UUID

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response

from apps.audit.models import AuditEvent
from apps.audit.serializers import AuditEventOutput
from config.api import ListParams, PrivateAPIView, actor, page_response, paged

from . import services
from .access import ROLE_PERMISSIONS, Permission, membership_for, require_platform_admin
from .models import Membership, Organization
from .serializers import (
    EditMembership,
    MembershipOutput,
    NewMembership,
    NewOrganization,
    OrganizationAccess,
    OrganizationOutput,
)


def access_data(member: Membership) -> dict[str, object]:
    return {
        "organization": OrganizationOutput(member.organization).data,
        "role": member.role,
        "permissions": sorted(ROLE_PERMISSIONS.get(member.role, frozenset())),
    }


class OrganizationsView(PrivateAPIView):
    @extend_schema(responses=OrganizationAccess(many=True))
    def get(self, request: Request) -> Response:
        members = (
            Membership.objects.select_related("organization")
            .filter(user=actor(request), is_active=True, organization__is_active=True)
            .order_by("organization__name", "organization_id")
        )
        return Response([access_data(member) for member in members])


class OrganizationView(PrivateAPIView):
    @extend_schema(responses=OrganizationAccess)
    def get(self, request: Request, org_id: UUID) -> Response:
        member = membership_for(actor(request), org_id, Permission.ORGANIZATION_READ)
        return Response(access_data(member))


class PlatformOrganizationsView(PrivateAPIView):
    @extend_schema(responses=OrganizationOutput(many=True))
    def get(self, request: Request) -> Response:
        require_platform_admin(actor(request))
        return Response(
            OrganizationOutput(Organization.objects.order_by("name", "id"), many=True).data
        )

    @extend_schema(request=NewOrganization, responses={201: OrganizationOutput})
    def post(self, request: Request) -> Response:
        require_platform_admin(actor(request))
        data = NewOrganization(data=request.data)
        data.is_valid(raise_exception=True)
        fields = data.validated_data
        org = services.create_organization(
            actor(request),
            slug=fields["slug"],
            name=fields["name"],
            timezone_name=fields["timezone"],
            initial_admin_username=fields["initial_admin_username"],
        )
        return Response(OrganizationOutput(org).data, status=status.HTTP_201_CREATED)


class ArchiveOrganizationView(PrivateAPIView):
    @extend_schema(request=None, responses=OrganizationOutput)
    def post(self, request: Request, org_id: UUID) -> Response:
        org = services.archive_organization(actor(request), org_id)
        return Response(OrganizationOutput(org).data)


class MembershipsView(PrivateAPIView):
    @extend_schema(
        operation_id="organizations_memberships_list",
        parameters=[ListParams],
        responses=paged("MembershipPage", MembershipOutput),
    )
    def get(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.MEMBERSHIP_MANAGE)
        params = ListParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        query = params.validated_data.get("search", "")
        rows = Membership.objects.filter(organization_id=org_id).select_related("user")
        if query:
            rows = rows.filter(Q(user__username__icontains=query) | Q(role__icontains=query))
        return page_response(request, rows.order_by("user__username", "id"), MembershipOutput)

    @extend_schema(request=NewMembership, responses={201: MembershipOutput})
    def post(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.MEMBERSHIP_MANAGE)
        data = NewMembership(data=request.data)
        data.is_valid(raise_exception=True)
        member = services.add_membership(actor(request), org_id, **data.validated_data)
        return Response(MembershipOutput(member).data, status=status.HTTP_201_CREATED)


class MembershipView(PrivateAPIView):
    @extend_schema(responses=MembershipOutput)
    def get(self, request: Request, org_id: UUID, membership_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.MEMBERSHIP_MANAGE)
        member = get_object_or_404(
            Membership.objects.select_related("user").filter(organization_id=org_id),
            pk=membership_id,
        )
        return Response(MembershipOutput(member).data)

    @extend_schema(request=EditMembership, responses=MembershipOutput)
    def patch(self, request: Request, org_id: UUID, membership_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.MEMBERSHIP_MANAGE)
        data = EditMembership(data=request.data)
        data.is_valid(raise_exception=True)
        member = services.change_membership(
            actor(request), org_id, membership_id, **data.validated_data
        )
        return Response(MembershipOutput(member).data)


class AuditEventsView(PrivateAPIView):
    @extend_schema(parameters=[ListParams], responses=paged("AuditEventPage", AuditEventOutput))
    def get(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.AUDIT_READ)
        params = ListParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        rows = AuditEvent.objects.filter(
            organization_id=org_id, action__icontains=params.validated_data.get("search", "")
        ).order_by("-occurred_at", "id")
        return page_response(request, rows, AuditEventOutput)

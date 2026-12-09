from enum import StrEnum
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.accounts.models import User

from .models import Membership, Organization, Role


class Permission(StrEnum):
    ORGANIZATION_READ = "organization.read"
    PEOPLE_READ = "people.read"
    PEOPLE_WRITE = "people.write"
    MEMBERSHIP_MANAGE = "membership.manage"
    AUDIT_READ = "audit.read"
    CATALOG_READ = "catalog.read"
    CATALOG_WRITE = "catalog.write"


READ = frozenset({Permission.ORGANIZATION_READ, Permission.PEOPLE_READ, Permission.CATALOG_READ})
ROLE_PERMISSIONS: dict[str, frozenset[Permission]] = {
    Role.ORG_ADMIN: frozenset(Permission),
    Role.OPERATOR: READ | {Permission.PEOPLE_WRITE, Permission.CATALOG_WRITE},
    Role.AUDITOR: READ | {Permission.AUDIT_READ},
    Role.VIEWER: READ,
}


def accessible_organizations(actor: User) -> QuerySet[Organization]:
    return Organization.objects.filter(
        is_active=True, memberships__user=actor, memberships__is_active=True
    )


def membership_for(
    actor: User,
    org_id: UUID,
    permission: Permission,
    *,
    lock: bool = False,
) -> Membership:
    scope = accessible_organizations(actor).filter(pk=org_id)
    if lock:
        # A fresh membership read after locking closes the window around concurrent revocation.
        if scope.select_for_update(of=("self",)).first() is None:
            raise NotFound()
    membership = (
        Membership.objects.select_related("organization")
        .filter(user=actor, organization_id=org_id, organization__is_active=True, is_active=True)
        .first()
    )
    if membership is None:
        raise NotFound()
    if permission not in ROLE_PERMISSIONS.get(membership.role, frozenset()):
        raise PermissionDenied()
    return membership


def require_platform_admin(actor: User) -> None:
    if not actor.is_platform_admin:
        raise PermissionDenied()

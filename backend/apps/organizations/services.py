from uuid import UUID, uuid4

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.models import Action
from apps.audit.services import record

from .access import Permission, membership_for, require_platform_admin
from .models import Membership, Organization, Role


def active_user(username: str) -> User:
    user = User.objects.filter(username=username, is_active=True).first()
    if user is None:
        raise ValidationError({"username": "An active account with this username is required."})
    return user


def create_organization(
    actor: User, *, slug: str, name: str, timezone_name: str, initial_admin_username: str
) -> Organization:
    require_platform_admin(actor)
    admin = active_user(initial_admin_username)
    if Organization.objects.filter(slug=slug).exists():
        raise ValidationError({"slug": "This slug is already in use."})
    try:
        with transaction.atomic():
            org = Organization.objects.create(slug=slug, name=name, timezone=timezone_name)
            membership = Membership.objects.create(
                organization=org, user=admin, role=Role.ORG_ADMIN
            )
            request_id = uuid4()
            record(
                Action.ORGANIZATION_CREATED, actor=actor, target_id=org.id, request_id=request_id
            )
            record(
                Action.MEMBERSHIP_CREATED,
                actor=actor,
                organization=org,
                target_id=membership.id,
                metadata={"role": Role.ORG_ADMIN},
                request_id=request_id,
            )
    except IntegrityError as error:
        if Organization.objects.filter(slug=slug).exists():
            raise ValidationError({"slug": "This slug is already in use."}) from error
        raise
    return org


@transaction.atomic
def archive_organization(actor: User, org_id: UUID) -> Organization:
    require_platform_admin(actor)
    org = Organization.objects.select_for_update().filter(pk=org_id).first()
    if org is None:
        raise NotFound()
    if org.is_active:
        org.is_active = False
        org.archived_at = timezone.now()
        org.save(update_fields=["is_active", "archived_at"])
        record(Action.ORGANIZATION_ARCHIVED, actor=actor, target_id=org.id)
    return org


@transaction.atomic
def add_membership(actor: User, org_id: UUID, *, username: str, role: str) -> Membership:
    context = membership_for(actor, org_id, Permission.MEMBERSHIP_MANAGE, lock=True)
    user = active_user(username)
    if Membership.objects.filter(organization_id=org_id, user=user).exists():
        raise ValidationError({"username": "This account already has a membership."})
    membership = Membership.objects.create(organization=context.organization, user=user, role=role)
    record(
        Action.MEMBERSHIP_CREATED,
        actor=actor,
        organization=context.organization,
        target_id=membership.id,
        metadata={"role": role},
    )
    return membership


@transaction.atomic
def change_membership(
    actor: User,
    org_id: UUID,
    membership_id: UUID,
    *,
    role: str | None = None,
    is_active: bool | None = None,
) -> Membership:
    context = membership_for(actor, org_id, Permission.MEMBERSHIP_MANAGE, lock=True)
    members = Membership.objects.filter(organization_id=org_id)
    member = members.select_related("user").filter(pk=membership_id).first()
    if member is None:
        raise NotFound()

    new_role = role if role is not None else member.role
    active = is_active if is_active is not None else member.is_active
    if member.user_id == actor.id and new_role != member.role:
        raise PermissionDenied("You cannot change your own role.")
    if active and not member.user.is_active:
        raise ValidationError({"is_active": "The user account is disabled."})
    if (
        member.is_active
        and member.role == Role.ORG_ADMIN
        and (not active or new_role != Role.ORG_ADMIN)
        and not members.exclude(pk=member.pk)
        .filter(role=Role.ORG_ADMIN, is_active=True, user__is_active=True)
        .exists()
    ):
        raise ValidationError({"role": "An active organization administrator must remain."})
    if (member.role, member.is_active) != (new_role, active):
        old_role, old_active = member.role, member.is_active
        member.role, member.is_active = new_role, active
        member.save(update_fields=["role", "is_active"])
        record(
            Action.MEMBERSHIP_CHANGED,
            actor=actor,
            organization=context.organization,
            target_id=member.id,
            metadata={
                "old_role": old_role,
                "role": new_role,
                "was_active": old_active,
                "is_active": active,
            },
        )
    return member

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from rest_framework import serializers

from config.api import StrictInput

from .access import Permission
from .models import Membership, Organization, Role


class OrganizationOutput(serializers.ModelSerializer[Organization]):
    class Meta:
        model = Organization
        fields = ("id", "slug", "name", "timezone", "is_active", "archived_at")


class OrganizationAccess(serializers.Serializer[object]):
    organization = OrganizationOutput()
    role = serializers.ChoiceField(choices=Role.values)
    permissions = serializers.ListField(child=serializers.ChoiceField(choices=list(Permission)))


class NewOrganization(StrictInput):
    slug = serializers.RegexField(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
    name = serializers.CharField(max_length=180)
    timezone = serializers.CharField(max_length=64)
    initial_admin_username = serializers.CharField(max_length=150)

    def validate_timezone(self, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise serializers.ValidationError("Provide a valid IANA timezone.") from error
        return value


class MembershipOutput(serializers.ModelSerializer[Membership]):
    role = serializers.ChoiceField(choices=Role.values, read_only=True)
    username = serializers.CharField(source="user.username")

    class Meta:
        model = Membership
        fields = ("id", "user", "username", "role", "is_active")


class NewMembership(StrictInput):
    username = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=Role.values)


class EditMembership(StrictInput):
    role = serializers.ChoiceField(choices=Role.values, required=False)
    is_active = serializers.BooleanField(required=False)

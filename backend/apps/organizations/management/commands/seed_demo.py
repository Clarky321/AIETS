import os
from argparse import ArgumentParser
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.organizations.models import Membership, Organization, Role
from apps.people.models import Department, Employee

DEMO_ORGANIZATIONS = (
    ("demo-7cvetov", "7ЦВЕТОВ"),
    ("demo-7cvetov-decor", "7ЦВЕТОВ-ДЕКОР"),
    ("demo-prostocvety", "ПРОСТОЦВЕТЫ"),
)


class Command(BaseCommand):
    help = "Create the three demo organizations and synthetic employees for local development."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--admin-username", help="Grant new demo memberships to this account.")

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> str:
        if not settings.DEBUG and os.environ.get("AIETS_ALLOW_DEMO_DATA") != "1":
            raise CommandError("Demo seed is disabled. Enable it only in a local test stack.")

        admin = None
        if username := options.get("admin_username"):
            admin = User.objects.filter(
                username=username, is_platform_admin=True, is_active=True
            ).first()
            if admin is None:
                raise CommandError("An active platform administrator is required.")

        for position, (slug, name) in enumerate(DEMO_ORGANIZATIONS, start=1):
            org, _ = Organization.objects.get_or_create(
                slug=slug, defaults={"name": name, "timezone": "Europe/Moscow"}
            )
            if not org.is_active:
                continue
            if admin is not None:
                Membership.objects.get_or_create(
                    organization=org, user=admin, defaults={"role": Role.ORG_ADMIN}
                )
            department, _ = Department.objects.get_or_create(
                organization=org, code="DEMO-IT", defaults={"name": "Демо ИТ"}
            )
            if department.archived_at is not None:
                continue
            for number in range(1, 3):
                Employee.objects.get_or_create(
                    organization=org,
                    employee_code=f"DEMO-{position}-{number}",
                    defaults={
                        "display_name": f"Демо сотрудник {position}.{number}",
                        "department": department,
                    },
                )
        return "Demo data is available."

import getpass
import sys
import warnings
from argparse import ArgumentParser
from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from apps.accounts.models import User


class LocalAccountCommand(BaseCommand):
    platform_admin = False

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("username")
        parser.add_argument(
            "--password-stdin", action="store_true", help="Read one password from standard input."
        )

    def handle(self, *args: Any, **options: Any) -> str:
        username = User.normalize_username(options["username"].strip())
        existing = User.objects.filter(username=username).first()
        if existing:
            if self.platform_admin and existing.is_platform_admin and existing.is_active:
                return "Platform administrator already exists."
            raise CommandError("The username already exists.")

        user = User(username=username, is_platform_admin=self.platform_admin)
        try:
            user.clean_fields(exclude=["password"])
            password = self.read_password(from_stdin=options["password_stdin"])
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        user.set_password(password)
        try:
            with transaction.atomic():
                user.save(force_insert=True)
        except IntegrityError as error:
            raise CommandError("The account could not be created.") from error
        return "Account created."

    @staticmethod
    def read_password(*, from_stdin: bool) -> str:
        if from_stdin:
            if sys.stdin.isatty():
                raise CommandError(
                    "Pipe a password from a trusted source or omit --password-stdin."
                )
            return sys.stdin.readline().rstrip("\r\n")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                password = getpass.getpass("Password: ")
                confirmation = getpass.getpass("Repeat password: ")
            except getpass.GetPassWarning as error:
                raise CommandError(
                    "Use a terminal or pipe a password with --password-stdin."
                ) from error
        if password != confirmation:
            raise CommandError("Passwords do not match.")
        return password

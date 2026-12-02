from ..local_account import LocalAccountCommand


class Command(LocalAccountCommand):
    help = "Create a platform administrator without changing any existing account."
    platform_admin = True

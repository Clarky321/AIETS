import os

from .base import *

DEBUG = True
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or "django-insecure-local-dev-only"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

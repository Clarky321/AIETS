from uuid import UUID

import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client


def test_liveness_without_database_access(client: Client) -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "live"}
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.django_db
def test_readiness_uses_postgresql(client: Client) -> None:
    assert connection.vendor == "postgresql"
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("method", ["get", "post"])
def test_unknown_api_route_returns_json_404(method: str) -> None:
    response = Client(enforce_csrf_checks=True).generic(method.upper(), "/api/v1/missing")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not found."}


def test_schema_includes_only_health_operations(client: Client) -> None:
    response = client.get("/api/v1/schema")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert set(paths) == {"/api/v1/health/live", "/api/v1/health/ready"}
    assert set(paths["/api/v1/health/ready"]["get"]["responses"]) == {"200", "503"}


@pytest.mark.django_db
def test_initial_schema_uses_custom_user() -> None:
    user_model = get_user_model()
    user = user_model.objects.create_user(username="foundation-test")
    assert user_model._meta.label == "accounts.User"
    assert isinstance(user.pk, UUID)
    assert not user.has_usable_password()
    assert user_model.objects.get(pk=user.pk).username == "foundation-test"

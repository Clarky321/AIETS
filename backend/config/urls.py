from django.http import HttpRequest, JsonResponse
from django.urls import include, path, re_path
from django.views.decorators.csrf import csrf_exempt
from drf_spectacular.views import SpectacularJSONAPIView
from rest_framework.permissions import AllowAny

from . import health


@csrf_exempt
def api_not_found(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"detail": "Not found."}, status=404)


urlpatterns = [
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.organizations.urls")),
    path("api/v1/organizations/<uuid:org_id>/", include("apps.people.urls")),
    path("api/v1/organizations/<uuid:org_id>/", include("apps.catalog.urls")),
    path("api/v1/health/live", health.live),
    path("api/v1/health/ready", health.ready),
    path(
        "api/v1/schema",
        SpectacularJSONAPIView.as_view(authentication_classes=[], permission_classes=[AllowAny]),
    ),
    re_path(r"^api(?:/.*)?$", api_not_found),
]

from django.db import OperationalError, connections
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response


@extend_schema(
    operation_id="healthLive",
    responses={
        200: inline_serializer(
            name="LiveHealth", fields={"status": serializers.ChoiceField(choices=["live"])}
        )
    },
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def live(request: Request) -> Response:
    return Response({"status": "live"}, headers={"Cache-Control": "no-store"})


@extend_schema(
    operation_id="healthReady",
    responses={
        200: inline_serializer(
            name="ReadyHealth", fields={"status": serializers.ChoiceField(choices=["ready"])}
        ),
        503: inline_serializer(
            name="UnavailableHealth",
            fields={"status": serializers.ChoiceField(choices=["unavailable"])},
        ),
    },
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def ready(request: Request) -> Response:
    headers = {"Cache-Control": "no-store"}
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
    except OperationalError:
        return Response(
            {"status": "unavailable"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers=headers,
        )
    return Response({"status": "ready"}, headers=headers)

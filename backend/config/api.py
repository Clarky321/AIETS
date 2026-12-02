from collections.abc import Mapping
from typing import Any, cast

from django.db.models import Model, QuerySet
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User


class PrivateAPIView(APIView):
    def finalize_response(
        self, request: Request, response: Response, *args: object, **kwargs: object
    ) -> Response:
        result = super().finalize_response(request, response, *args, **kwargs)
        result["Cache-Control"] = "no-store"
        return result


def actor(request: Request) -> User:
    return cast(User, request.user)


class ListParams(serializers.Serializer[object]):
    page = serializers.IntegerField(min_value=1, required=False)
    page_size = serializers.IntegerField(min_value=1, max_value=100, required=False)
    search = serializers.CharField(max_length=120, required=False, allow_blank=True)


class BoundedPages(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


def page_response[M: Model](
    request: Request,
    rows: QuerySet[M],
    serializer: type[serializers.Serializer[Any]],
) -> Response:
    pages = BoundedPages()
    page = pages.paginate_queryset(rows, request)
    assert page is not None
    return pages.get_paginated_response(serializer(page, many=True).data)


class StrictInput(serializers.Serializer[object]):
    def to_internal_value(self, data: Any) -> Any:
        if isinstance(data, Mapping) and (unexpected := data.keys() - self.fields.keys()):
            raise serializers.ValidationError({key: "Unexpected field." for key in unexpected})
        return super().to_internal_value(data)


def paged[M: Model](name: str, serializer: type[serializers.Serializer[M]]) -> Any:
    return inline_serializer(
        name=name,
        fields={
            "count": serializers.IntegerField(),
            "next": serializers.URLField(allow_null=True),
            "previous": serializers.URLField(allow_null=True),
            "results": serializer(many=True),
        },
    )

from typing import ClassVar
from uuid import UUID

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_serializer, extend_schema_view
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.organizations.access import Permission, membership_for
from config.api import PrivateAPIView, StrictInput, actor, page_response, paged

from . import services
from .models import CatalogEntry, Category, ItemModel, ItemType, Location, Manufacturer
from .serializers import (
    CatalogParams,
    CategoryInput,
    CategoryOutput,
    EntryOutput,
    ItemModelInput,
    ItemModelOutput,
    ItemModelParams,
    ItemTypeInput,
    ItemTypeOutput,
    ItemTypeParams,
    LocationInput,
    LocationOutput,
    LocationParams,
    ManufacturerInput,
    ManufacturerOutput,
    TreeParams,
)


class CatalogViewSet(viewsets.ViewSet, PrivateAPIView):
    model: ClassVar[type[CatalogEntry]]
    input_serializer: ClassVar[type[serializers.Serializer[object]]]
    output_serializer: ClassVar[type[EntryOutput]]
    params: ClassVar[type[CatalogParams]] = CatalogParams
    search_fields: ClassVar[tuple[str, ...]] = ("name",)
    related: ClassVar[tuple[str, ...]] = ()
    filters: ClassVar[tuple[str, ...]] = ()

    def list(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.CATALOG_READ)
        params = self.params(data=request.query_params.dict())
        params.is_valid(raise_exception=True)
        filters = params.validated_data
        rows = (
            services.scoped(self.model, org_id).select_related(*self.related)
            if self.related
            else (services.scoped(self.model, org_id))
        )
        state = filters.get("state", "active")
        if state != "all":
            rows = rows.filter(archived_at__isnull=state == "active")
        if filters.get("roots"):
            roots = {"parent__isnull": True}
            rows = rows.filter(**roots)
        refs = services.REFERENCES[self.model]
        for field in self.filters:
            if field not in filters:
                continue
            value = filters[field]
            if field in refs:
                get_object_or_404(services.scoped(refs[field], org_id), pk=value)
            rows = rows.filter(**{field: value})
        if self.model is ItemModel and (category := filters.get("category")):
            get_object_or_404(services.scoped(Category, org_id), pk=category)
            category_filter = {"item_type__category_id": category}
            rows = rows.filter(**category_filter)
        if search := filters.get("search"):
            match = Q()
            for field in self.search_fields:
                match |= Q(**{f"{field}__icontains": search})
            rows = rows.filter(match)
        return page_response(
            request, rows.order_by(filters.get("ordering", "name"), "id"), self.output_serializer
        )

    def retrieve(self, request: Request, org_id: UUID, entry_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.CATALOG_READ)
        row = get_object_or_404(services.scoped(self.model, org_id), pk=entry_id)
        return Response(self.output_serializer(row).data)

    def create(self, request: Request, org_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.CATALOG_WRITE)
        data = self.input_serializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.create_entry(actor(request), org_id, self.model, data.validated_data)
        return Response(self.output_serializer(row).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request: Request, org_id: UUID, entry_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.CATALOG_WRITE)
        data = self.input_serializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        row = services.change_entry(
            actor(request), org_id, self.model, entry_id, data.validated_data
        )
        return Response(self.output_serializer(row).data)

    @action(detail=True, methods=["post"])
    def archive(self, request: Request, org_id: UUID, entry_id: UUID) -> Response:
        membership_for(actor(request), org_id, Permission.CATALOG_WRITE)
        data = StrictInput(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.archive_entry(actor(request), org_id, self.model, entry_id)
        return Response(self.output_serializer(row).data)


def catalog_schema[M: CatalogViewSet](resource: str, page_name: str, view: type[M]) -> type[M]:
    output = view.output_serializer
    operation = f"organizations_{resource}"
    page = paged(page_name, output)
    extend_schema_serializer(many=False)(type(page))
    return extend_schema_view(
        list=extend_schema(
            operation_id=f"{operation}_list",
            parameters=[view.params],
            responses=page,
        ),
        retrieve=extend_schema(operation_id=f"{operation}_retrieve", responses=output),
        create=extend_schema(
            operation_id=f"{operation}_create",
            request=view.input_serializer,
            responses={201: output},
        ),
        partial_update=extend_schema(
            operation_id=f"{operation}_partial_update",
            request=view.input_serializer,
            responses=output,
        ),
        archive=extend_schema(operation_id=f"{operation}_archive", request=None, responses=output),
    )(view)


class Locations(CatalogViewSet):
    model = Location
    input_serializer = LocationInput
    output_serializer = LocationOutput
    params = LocationParams
    search_fields = ("name", "code")
    related = ("parent",)
    filters = ("parent", "kind", "can_store")


class Categories(CatalogViewSet):
    model = Category
    input_serializer = CategoryInput
    output_serializer = CategoryOutput
    params = TreeParams
    search_fields = ("name", "code")
    related = ("parent",)
    filters = ("parent",)


class ItemTypes(CatalogViewSet):
    model = ItemType
    input_serializer = ItemTypeInput
    output_serializer = ItemTypeOutput
    params = ItemTypeParams
    search_fields = ("name", "code")
    related = ("category",)
    filters = ("category",)


class Manufacturers(CatalogViewSet):
    model = Manufacturer
    input_serializer = ManufacturerInput
    output_serializer = ManufacturerOutput


class ItemModels(CatalogViewSet):
    model = ItemModel
    input_serializer = ItemModelInput
    output_serializer = ItemModelOutput
    params = ItemModelParams
    search_fields = ("name", "sku", "model_no")
    related = ("item_type__category", "manufacturer")
    filters = ("item_type", "manufacturer", "tracking_mode")

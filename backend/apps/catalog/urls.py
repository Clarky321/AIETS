from django.urls import path

from . import views

urlpatterns = []
for segment, page, resource in (
    ("locations", "LocationPage", views.Locations),
    ("categories", "CategoryPage", views.Categories),
    ("item-types", "ItemTypePage", views.ItemTypes),
    ("manufacturers", "ManufacturerPage", views.Manufacturers),
    ("item-models", "ItemModelPage", views.ItemModels),
):
    view = views.catalog_schema(segment.replace("-", "_"), page, resource)
    urlpatterns.extend(
        [
            path(segment, view.as_view({"get": "list", "post": "create"})),
            path(
                f"{segment}/<uuid:entry_id>",
                view.as_view({"get": "retrieve", "patch": "partial_update"}),
            ),
            path(f"{segment}/<uuid:entry_id>/archive", view.as_view({"post": "archive"})),
        ]
    )

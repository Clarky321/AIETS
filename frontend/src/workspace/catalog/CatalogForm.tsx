import type { FormEvent } from "react";

import { catalogApi } from "../../api/catalog";
import type {
  CatalogEntry,
  CatalogInput,
  CatalogResource,
  LocationKind,
  TrackingMode,
} from "../../api/catalog";
import { ActionError, useAction } from "../shared";
import { ReferencePicker, SelectOptions } from "./Controls";
import { locationKinds, resources, trackingModes } from "./config";

function fieldsFor(resource: CatalogResource, fields: FormData): CatalogInput {
  const text = (name: string) => String(fields.get(name) ?? "").trim();
  const name = text("name");
  const code = text("code");
  switch (resource) {
    case "locations":
      return {
        name,
        code,
        parent: text("parent") || null,
        kind: text("kind") as LocationKind,
        can_store: fields.has("can_store"),
      };
    case "categories":
      return { name, code, parent: text("parent") || null };
    case "item-types":
      return { name, code, category: text("category") };
    case "manufacturers":
      return { name };
    case "item-models":
      return {
        name,
        sku: text("sku"),
        item_type: text("item_type"),
        manufacturer: text("manufacturer") || null,
        model_no: text("model_no"),
        tracking_mode: text("tracking_mode") as TrackingMode,
        description: text("description"),
      };
  }
}

export function CatalogForm({
  orgId,
  resource,
  entry,
  onAccessLost,
  onSaved,
  onCancel,
}: {
  orgId: string;
  resource: CatalogResource;
  entry?: CatalogEntry;
  onAccessLost: () => void;
  onSaved: (id: string) => void;
  onCancel: () => void;
}) {
  const action = useAction();
  const tree = resource === "locations" || resource === "categories";
  const location = entry && "kind" in entry ? entry : undefined;
  const type = entry && "category" in entry && !("sku" in entry) ? entry : undefined;
  const model = entry && "sku" in entry ? entry : undefined;
  const parent =
    entry && "parent" in entry && entry.parent
      ? { id: entry.parent, name: entry.parent_name ?? entry.parent }
      : undefined;
  const title = entry ? "Редактирование" : resources[resource].add;
  const usesCode = tree || resource === "item-types";

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = fieldsFor(resource, new FormData(event.currentTarget));
    void action.run(async () => {
      const row = await catalogApi.save(resource, orgId, input, entry?.id);
      onSaved(row.id);
    });
  }

  return (
    <div className="catalog-card">
      <h3 tabIndex={-1} ref={(node) => node?.focus()}>
        {title}
      </h3>
      <ActionError error={action.error} />
      <form className="catalog-form" onSubmit={submit}>
        <label>
          Название <input name="name" required maxLength={180} defaultValue={entry?.name} />
        </label>
        {usesCode && (
          <label>
            Код{" "}
            <input
              name="code"
              required
              maxLength={80}
              defaultValue={entry && "code" in entry ? entry.code : ""}
            />
          </label>
        )}
        {tree && (
          <ReferencePicker
            orgId={orgId}
            resource={resource}
            label="Родитель"
            name="parent"
            emptyLabel="Корневой узел"
            initial={parent}
            exclude={entry?.id}
            onAccessLost={onAccessLost}
          />
        )}
        {resource === "locations" && (
          <>
            <label>
              Вид места{" "}
              <select name="kind" defaultValue={location?.kind ?? "warehouse"}>
                <SelectOptions options={locationKinds} />
              </select>
            </label>
            <label className="checkbox">
              <input type="checkbox" name="can_store" defaultChecked={location?.can_store} />
              Разрешено хранение
            </label>
          </>
        )}
        {resource === "item-types" && (
          <ReferencePicker
            orgId={orgId}
            resource="categories"
            label="Категория"
            name="category"
            emptyLabel="Выберите категорию"
            required
            onAccessLost={onAccessLost}
            initial={type && { id: type.category, name: type.category_name }}
          />
        )}
        {resource === "item-models" && (
          <>
            <label>
              SKU <input name="sku" required maxLength={80} defaultValue={model?.sku} />
            </label>
            <label>
              Номер модели <input name="model_no" maxLength={120} defaultValue={model?.model_no} />
            </label>
            <ReferencePicker
              orgId={orgId}
              resource="item-types"
              label="Тип техники"
              name="item_type"
              emptyLabel="Выберите тип"
              required
              onAccessLost={onAccessLost}
              initial={model && { id: model.item_type, name: model.item_type_name }}
            />
            <ReferencePicker
              orgId={orgId}
              resource="manufacturers"
              label="Производитель"
              name="manufacturer"
              emptyLabel="Без производителя"
              onAccessLost={onAccessLost}
              initial={
                model?.manufacturer
                  ? { id: model.manufacturer, name: model.manufacturer_name ?? model.manufacturer }
                  : undefined
              }
            />
            <label>
              Режим учёта{" "}
              <select name="tracking_mode" defaultValue={model?.tracking_mode ?? "SERIALIZED"}>
                <SelectOptions options={trackingModes} />
              </select>
            </label>
            <p>Единица учёта · шт.</p>
            <label className="catalog-wide">
              Описание{" "}
              <textarea
                name="description"
                rows={4}
                maxLength={4000}
                defaultValue={model?.description}
              />
            </label>
          </>
        )}
        <div className="filters catalog-wide">
          <button type="submit" disabled={action.busy}>
            Сохранить
          </button>
          <button type="button" disabled={action.busy} onClick={onCancel}>
            Отмена
          </button>
        </div>
      </form>
    </div>
  );
}

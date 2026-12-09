import { useCallback, useState } from "react";

import { catalogApi } from "../../api/catalog";
import type { CatalogEntry, CatalogQuery, CatalogResource } from "../../api/catalog";
import { Loading, Pages, Table } from "../shared";
import { ReferencePicker, SelectOptions, useCatalogRead, useDebouncedSearch } from "./Controls";
import { locationKinds, resources, states, trackingModes } from "./config";

function summary(entry: CatalogEntry) {
  if ("kind" in entry) {
    return `${locationKinds[entry.kind]} · ${entry.can_store ? "хранение разрешено" : "хранение запрещено"}`;
  }
  if ("sku" in entry) return `${entry.item_type_name} · ${trackingModes[entry.tracking_mode]}`;
  if ("category_name" in entry) return entry.category_name;
  if ("parent_name" in entry) return entry.parent_name ?? "Корневой узел";
}

export function CatalogTable({
  orgId,
  resource,
  onAccessLost,
  open,
}: {
  orgId: string;
  resource: CatalogResource;
  onAccessLost: () => void;
  open: (id: string) => void;
}) {
  const [filters, setFilters] = useState<CatalogQuery>({ state: "active", ordering: "name" });
  const [searchText, setSearchText] = useState("");
  const [page, setPage] = useState(1);
  const search = useDebouncedSearch(searchText);
  const load = useCallback(
    (signal: AbortSignal) => catalogApi.list(resource, orgId, { ...filters, page, search }, signal),
    [resource, orgId, filters, page, search],
  );
  const query = useCatalogRead(load, orgId, onAccessLost);
  const config = resources[resource];
  const extra = resource !== "manufacturers";
  const ordering = {
    name: "Название ↑",
    "-name": "Название ↓",
    ...(config.code === "SKU"
      ? { sku: "SKU ↑", "-sku": "SKU ↓" }
      : config.code
        ? { code: "Код ↑", "-code": "Код ↓" }
        : {}),
  };

  function update(next: CatalogQuery) {
    setFilters((previous) => ({ ...previous, ...next }));
    setPage(1);
  }

  return (
    <>
      <div className="filters catalog-filters">
        <label>
          Поиск{" "}
          <input
            type="search"
            maxLength={120}
            value={searchText}
            onChange={(event) => {
              setSearchText(event.target.value);
              setPage(1);
            }}
          />
        </label>
        <label>
          Состояние{" "}
          <select
            value={filters.state}
            onChange={(event) => {
              update({ state: event.target.value as CatalogQuery["state"] });
            }}
          >
            <SelectOptions options={states} />
          </select>
        </label>
        <label>
          Сортировка{" "}
          <select
            value={filters.ordering}
            onChange={(event) => {
              update({ ordering: event.target.value as CatalogQuery["ordering"] });
            }}
          >
            <SelectOptions options={ordering} />
          </select>
        </label>
        {resource === "locations" && (
          <>
            <label>
              Вид места{" "}
              <select
                onChange={(event) => {
                  update({ kind: (event.target.value || undefined) as CatalogQuery["kind"] });
                }}
              >
                <option value="">Все виды</option>
                <SelectOptions options={locationKinds} />
              </select>
            </label>
            <label>
              Хранение{" "}
              <select
                onChange={(event) => {
                  const value = event.target.value;
                  update({ can_store: value === "" ? undefined : value === "true" });
                }}
              >
                <option value="">Любое</option>
                <option value="true">Разрешено</option>
                <option value="false">Запрещено</option>
              </select>
            </label>
          </>
        )}
        {resource === "item-models" && (
          <label>
            Режим учёта{" "}
            <select
              onChange={(event) => {
                update({
                  tracking_mode: (event.target.value || undefined) as CatalogQuery["tracking_mode"],
                });
              }}
            >
              <option value="">Все режимы</option>
              <SelectOptions options={trackingModes} />
            </select>
          </label>
        )}
      </div>
      {(resource === "item-types" || resource === "item-models") && (
        <div className="filters catalog-filters">
          <ReferencePicker
            orgId={orgId}
            resource="categories"
            label="Категория"
            name="category"
            emptyLabel="Все категории"
            all
            onAccessLost={onAccessLost}
            onPick={(row) => update({ category: row?.id })}
          />
          {resource === "item-models" && (
            <>
              <ReferencePicker
                orgId={orgId}
                resource="item-types"
                label="Тип техники"
                name="item_type"
                emptyLabel="Все типы"
                all
                onAccessLost={onAccessLost}
                onPick={(row) => update({ item_type: row?.id })}
              />
              <ReferencePicker
                orgId={orgId}
                resource="manufacturers"
                label="Производитель"
                name="manufacturer"
                emptyLabel="Все производители"
                all
                onAccessLost={onAccessLost}
                onPick={(row) => update({ manufacturer: row?.id })}
              />
            </>
          )}
        </div>
      )}
      {!query.data ? (
        <Loading error={query.error} reload={query.reload} />
      ) : query.data.count ? (
        <>
          <Table
            headings={[
              "Название",
              ...(config.code ? [config.code] : []),
              ...(extra ? ["Сведения"] : []),
              "Состояние",
            ]}
          >
            {query.data.results.map((entry) => (
              <tr key={entry.id}>
                <td>
                  <button className="catalog-link" type="button" onClick={() => open(entry.id)}>
                    {entry.name}
                  </button>
                </td>
                {config.code && (
                  <td>{"sku" in entry ? entry.sku : "code" in entry ? entry.code : ""}</td>
                )}
                {extra && <td>{summary(entry)}</td>}
                <td>{entry.archived_at ? "В архиве" : "Активная"}</td>
              </tr>
            ))}
          </Table>
          <Pages result={query.data} page={page} setPage={setPage} />
        </>
      ) : (
        <p>Записей нет.</p>
      )}
    </>
  );
}

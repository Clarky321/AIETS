import type { components } from "./schema";
import { client, csrf, value } from "./workspace";
import type { Page } from "./workspace";

type Schemas = components["schemas"];
export type LocationKind = Schemas["KindEnum"];
export type TrackingMode = Schemas["TrackingModeEnum"];
export type CatalogResource =
  "locations" | "categories" | "item-types" | "manufacturers" | "item-models";
export type TreeResource = "locations" | "categories";

export type CatalogEntry =
  | Schemas["LocationOutput"]
  | Schemas["CategoryOutput"]
  | Schemas["ItemTypeOutput"]
  | Schemas["ManufacturerOutput"]
  | Schemas["ItemModelOutput"];

export type CatalogInput =
  | Schemas["LocationInput"]
  | Schemas["CategoryInput"]
  | Schemas["ItemTypeInput"]
  | Schemas["ManufacturerInput"]
  | Schemas["ItemModelInput"];

export type CatalogQuery = {
  page?: number;
  page_size?: number;
  search?: string;
  state?: "active" | "archived" | "all";
  ordering?: "name" | "-name" | "code" | "-code" | "sku" | "-sku";
  parent?: string;
  roots?: boolean;
  kind?: LocationKind;
  can_store?: boolean;
  category?: string;
  item_type?: string;
  manufacturer?: string;
  tracking_mode?: TrackingMode;
};

const root = "/api/v1/organizations/{org_id}";

export const catalogApi = {
  async list(
    resource: CatalogResource,
    org_id: string,
    query: CatalogQuery,
    signal: AbortSignal,
  ): Promise<Page<CatalogEntry>> {
    const { ordering, ...filters } = query;
    const path = { org_id };
    if (resource === "manufacturers") {
      const byName = ordering === "name" || ordering === "-name" ? ordering : undefined;
      return value(
        await client.GET(`${root}/manufacturers`, {
          params: { path, query: { ...filters, ordering: byName } },
          signal,
        }),
      );
    }
    if (resource === "item-models") {
      const byModel = ordering === "code" || ordering === "-code" ? undefined : ordering;
      return value(
        await client.GET(`${root}/item-models`, {
          params: { path, query: { ...filters, ordering: byModel } },
          signal,
        }),
      );
    }
    const byCode = ordering === "sku" || ordering === "-sku" ? undefined : ordering;
    return value(
      await client.GET(`${root}/${resource}`, {
        params: { path, query: { ...filters, ordering: byCode } },
        signal,
      }),
    );
  },
  async detail(
    resource: CatalogResource,
    org_id: string,
    entry_id: string,
    signal: AbortSignal,
  ): Promise<CatalogEntry> {
    return value(
      await client.GET(`${root}/${resource}/{entry_id}`, {
        params: { path: { org_id, entry_id } },
        signal,
      }),
    );
  },
  async save(resource: CatalogResource, org_id: string, body: CatalogInput, entry_id?: string) {
    const headers = await csrf();
    if (entry_id) {
      return value(
        await client.PATCH(`${root}/${resource}/{entry_id}`, {
          params: { path: { org_id, entry_id } },
          headers,
          body,
        }),
      );
    }
    return value(
      await client.POST(`${root}/${resource}`, {
        params: { path: { org_id } },
        headers,
        body,
      }),
    );
  },
  async archive(resource: CatalogResource, org_id: string, entry_id: string) {
    return value(
      await client.POST(`${root}/${resource}/{entry_id}/archive`, {
        params: { path: { org_id, entry_id } },
        headers: await csrf(),
      }),
    );
  },
};

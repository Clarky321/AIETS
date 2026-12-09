import { useCallback, useEffect, useState } from "react";

import { catalogApi } from "../../api/catalog";
import type { CatalogResource } from "../../api/catalog";
import { ApiError, api } from "../../api/workspace";
import { Loading, Pages, useRead } from "../shared";

export function useDebouncedSearch(value: string) {
  const [search, setSearch] = useState(value.trim());
  useEffect(() => {
    const pending = window.setTimeout(() => setSearch(value.trim()), 240);
    return () => window.clearTimeout(pending);
  }, [value]);
  return search;
}

export function useCatalogRead<T>(
  load: (signal: AbortSignal) => Promise<T>,
  orgId: string,
  onAccessLost: () => void,
) {
  const result = useRead(load);
  useEffect(() => {
    const error = result.error;
    if (!(error instanceof ApiError) || ![401, 403, 404].includes(error.status)) return;
    const controller = new AbortController();
    void api.organizations(controller.signal).then(
      (access) => {
        if (!controller.signal.aborted && !access.some((row) => row.organization.id === orgId)) {
          onAccessLost();
        }
      },
      (reason: unknown) => {
        if (
          !controller.signal.aborted &&
          reason instanceof ApiError &&
          [401, 403].includes(reason.status)
        ) {
          onAccessLost();
        }
      },
    );
    return () => controller.abort();
  }, [result.error, orgId, onAccessLost]);
  return result;
}

export function SelectOptions({ options }: { options: Record<string, string> }) {
  return Object.entries(options).map(([value, name]) => (
    <option value={value} key={value}>
      {name}
    </option>
  ));
}

export type Reference = { id: string; name: string };
export function ReferencePicker({
  orgId,
  resource,
  label,
  name,
  onAccessLost,
  initial,
  required,
  all = false,
  emptyLabel,
  exclude,
  onPick,
}: {
  orgId: string;
  resource: Extract<CatalogResource, "locations" | "categories" | "manufacturers" | "item-types">;
  label: string;
  name: string;
  onAccessLost: () => void;
  initial?: Reference;
  required?: boolean;
  all?: boolean;
  emptyLabel: string;
  exclude?: string;
  onPick?: (reference?: Reference) => void;
}) {
  const [selection, setSelection] = useState(initial);
  const [input, setInput] = useState("");
  const [page, setPage] = useState(1);
  const search = useDebouncedSearch(input);
  const load = useCallback(
    (signal: AbortSignal) =>
      catalogApi.list(
        resource,
        orgId,
        {
          search,
          page,
          page_size: 20,
          state: all ? "all" : "active",
        },
        signal,
      ),
    [resource, orgId, search, page, all],
  );
  const results = useCatalogRead(load, orgId, onAccessLost);
  const options = results.data?.results.filter((entry) => entry.id !== exclude) ?? [];
  return (
    <div className="catalog-reference">
      <label>
        {label}
        <select
          name={name}
          required={required}
          value={selection?.id ?? ""}
          onChange={(event) => {
            const picked = options.find((option) => option.id === event.target.value);
            setSelection(picked);
            onPick?.(picked);
          }}
        >
          <option value="">{emptyLabel}</option>
          {selection && !options.some((entry) => entry.id === selection.id) && (
            <option value={selection.id}>{selection.name}</option>
          )}
          {options.map((entry) => (
            <option key={entry.id} value={entry.id}>
              {entry.name}
              {entry.archived_at ? " (архив)" : ""}
            </option>
          ))}
        </select>
      </label>
      <label className="catalog-reference-search">
        Поиск в списке «{label}»
        <input
          type="search"
          maxLength={120}
          value={input}
          onChange={(event) => {
            setPage(1);
            setInput(event.target.value);
          }}
        />
      </label>
      {results.data ? (
        results.data.previous || results.data.next ? (
          <Pages result={results.data} page={page} setPage={setPage} />
        ) : null
      ) : (
        <Loading error={results.error} reload={results.reload} />
      )}
    </div>
  );
}

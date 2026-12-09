import { useCallback, useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";

import { ApiError, describeError } from "../api/workspace";
import type { Page, Role, Search, State } from "../api/workspace";

type Loader<T> = (signal: AbortSignal) => Promise<T>;

export function useRead<T>(load: Loader<T>) {
  const [version, setVersion] = useState(0);
  const [snapshot, setSnapshot] = useState<{
    load: Loader<T>;
    version: number;
    data?: T;
    error?: unknown;
  }>();
  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setSnapshot({ load, version, data });
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setSnapshot({ load, version, error });
      },
    );
    return () => controller.abort();
  }, [load, version]);
  const current = snapshot?.load === load && snapshot.version === version ? snapshot : undefined;
  const reload = useCallback(() => setVersion((previous) => previous + 1), []);
  return { ...current, reload };
}

export function useAction(onSuccess?: () => void) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(work: () => Promise<unknown>, after?: () => void) {
    setBusy(true);
    setError("");
    try {
      await work();
      after?.();
      onSuccess?.();
    } catch (reason) {
      setError(describeError(reason));
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run };
}

export function usePages<T>(
  orgId: string,
  fetchPage: (orgId: string, query: Search, signal: AbortSignal) => Promise<Page<T>>,
  onAccessLost: () => void,
) {
  const [search, setSearch] = useState("");
  const [state, setState] = useState<State>("active");
  const [page, setPage] = useState(1);
  const load = useCallback(
    (signal: AbortSignal) => fetchPage(orgId, { page, search, state }, signal),
    [fetchPage, orgId, page, search, state],
  );
  const query = useRead(load);
  useEffect(() => {
    if (query.error instanceof ApiError && [401, 403, 404].includes(query.error.status)) {
      if (query.error.status === 404 && page > 1) return;
      onAccessLost();
    }
  }, [query.error, onAccessLost, page]);
  function filter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setSearch(String(values.get("search") ?? "").trim());
    setState((values.get("state") ?? "active") as State);
    setPage(1);
    query.reload();
  }
  return {
    ...query,
    page,
    setPage,
    filter,
    refresh: () => {
      setPage(1);
      query.reload();
    },
  };
}

export function Loading({ error, reload }: { error: unknown; reload: () => void }) {
  return error ? (
    <div role="alert" className="feedback">
      <span>{describeError(error)}</span>
      <button type="button" onClick={reload}>
        Повторить запрос
      </button>
    </div>
  ) : (
    <p>Загрузка…</p>
  );
}

export function ActionError({ error }: { error: string }) {
  return error ? (
    <p role="alert" className="error">
      {error}
    </p>
  ) : null;
}

export function Filters({
  onSubmit,
  states = false,
}: {
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  states?: boolean;
}) {
  return (
    <form className="filters" onSubmit={onSubmit}>
      <label>
        Поиск <input name="search" type="search" maxLength={120} />
      </label>
      {states && (
        <label>
          Состояние
          <select name="state">
            <option value="active">Активные</option>
            <option value="inactive">Неактивные</option>
            <option value="all">Все</option>
          </select>
        </label>
      )}
      <button>Найти</button>
    </form>
  );
}

export function Pages({
  result,
  page,
  setPage,
}: {
  result: Pick<Page<unknown>, "count" | "next" | "previous">;
  page: number;
  setPage: (page: number) => void;
}) {
  return (
    <div className="pagination">
      <p>Всего: {result.count}</p>
      {(result.previous || result.next) && (
        <>
          <button type="button" disabled={!result.previous} onClick={() => setPage(page - 1)}>
            Назад
          </button>
          <span>Страница {page}</span>
          <button type="button" disabled={!result.next} onClick={() => setPage(page + 1)}>
            Далее
          </button>
        </>
      )}
    </div>
  );
}

export function Table({ headings, children }: { headings: string[]; children: ReactNode }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {headings.map((label) => (
              <th key={label} scope="col">
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export const roles: Record<Role, string> = {
  org_admin: "Администратор организации",
  operator: "Оператор",
  auditor: "Аудитор",
  viewer: "Просмотр",
};

export function RoleSelect({
  value = "viewer",
  disabled = false,
}: {
  value?: Role;
  disabled?: boolean;
}) {
  return (
    <select name="role" defaultValue={value} disabled={disabled}>
      {Object.entries(roles).map(([key, label]) => (
        <option key={key} value={key}>
          {label}
        </option>
      ))}
    </select>
  );
}

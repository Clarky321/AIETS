import { useCallback, useState } from "react";

import { catalogApi } from "../../api/catalog";
import type { CatalogEntry, TreeResource } from "../../api/catalog";
import { Loading, Pages } from "../shared";
import { useCatalogRead } from "./Controls";
import { locationKinds } from "./config";

type TreeProps = {
  orgId: string;
  resource: TreeResource;
  onAccessLost: () => void;
  open: (id: string) => void;
};

type BranchProps = TreeProps & { includeArchived: boolean };

export function CatalogTree(props: TreeProps) {
  const [includeArchived, setIncludeArchived] = useState(false);
  return (
    <>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={includeArchived}
          onChange={(event) => setIncludeArchived(event.target.checked)}
        />{" "}
        Показать архивные
      </label>
      <Branch key={String(includeArchived)} {...props} includeArchived={includeArchived} />
    </>
  );
}

function Branch({ parent, ...props }: BranchProps & { parent?: string }) {
  const { orgId, resource, onAccessLost, includeArchived } = props;
  const [page, setPage] = useState(1);
  const load = useCallback(
    (signal: AbortSignal) =>
      catalogApi.list(
        resource,
        orgId,
        {
          page,
          parent,
          roots: parent ? undefined : true,
          state: includeArchived ? "all" : "active",
        },
        signal,
      ),
    [orgId, resource, page, parent, includeArchived],
  );
  const branch = useCatalogRead(load, orgId, onAccessLost);
  if (!branch.data) return <Loading error={branch.error} reload={branch.reload} />;
  if (!branch.data.count) return <p>{parent ? "Нет вложенных записей." : "Записей нет."}</p>;
  return (
    <>
      <ul className="catalog-tree">
        {branch.data.results.map((entry) => (
          <TreeNode key={entry.id} entry={entry} {...props} />
        ))}
      </ul>
      {(branch.data.next || branch.data.previous) && (
        <Pages result={branch.data} page={page} setPage={setPage} />
      )}
    </>
  );
}

function TreeNode({ entry, ...props }: BranchProps & { entry: CatalogEntry }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <li>
      <div className="catalog-tree-node">
        <button
          type="button"
          aria-expanded={expanded}
          aria-label={`Вложенные записи: ${entry.name}`}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? "−" : "+"}
        </button>
        <button type="button" className="catalog-link" onClick={() => props.open(entry.id)}>
          {entry.name}
        </button>
        {"kind" in entry && (
          <small>
            {locationKinds[entry.kind]} · {entry.can_store ? "Хранение" : "Без хранения"}
          </small>
        )}
        {entry.archived_at && <small>В архиве</small>}
      </div>
      {expanded && <Branch parent={entry.id} {...props} />}
    </li>
  );
}

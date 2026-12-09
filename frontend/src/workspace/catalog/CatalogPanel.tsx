import { useCallback, useState } from "react";

import { catalogApi } from "../../api/catalog";
import type { CatalogEntry, CatalogResource } from "../../api/catalog";
import { ActionError, Loading, useAction } from "../shared";
import { CatalogForm } from "./CatalogForm";
import { CatalogTable } from "./CatalogTable";
import { CatalogTree } from "./CatalogTree";
import { useCatalogRead } from "./Controls";
import { locationKinds, resources, trackingModes } from "./config";

type Scope = { orgId: string; canWrite: boolean; onAccessLost: () => void };
type ResourceScope = Scope & { resource: CatalogResource };
type Screen =
  | { kind: "browse" | "new" }
  | { kind: "detail"; id: string }
  | { kind: "edit"; entry: CatalogEntry };

const tabs = ["item-models", "categories", "item-types", "manufacturers"] as const;

export function CatalogPanel(props: Scope) {
  const [resource, setResource] = useState<(typeof tabs)[number]>("item-models");
  return (
    <section className="panel">
      <h2>Каталог</h2>
      <nav className="workspace-nav" aria-label="Справочники каталога">
        {tabs.map((tab) => (
          <button
            key={tab}
            type="button"
            aria-pressed={tab === resource}
            onClick={() => setResource(tab)}
          >
            {resources[tab].title}
          </button>
        ))}
      </nav>
      <CatalogSection key={resource} resource={resource} {...props} />
    </section>
  );
}

export function LocationsPanel(props: Scope) {
  return (
    <section className="panel">
      <CatalogSection resource="locations" {...props} />
    </section>
  );
}

function CatalogSection(props: ResourceScope) {
  const { resource, canWrite } = props;
  const [screen, setScreen] = useState<Screen>({ kind: "browse" });
  const [mode, setMode] = useState(resource === "locations" ? "tree" : "table");
  const config = resources[resource];
  const tree = resource === "locations" || resource === "categories";
  const browse = () => setScreen({ kind: "browse" });
  const open = (id: string) => setScreen({ kind: "detail", id });

  return (
    <section className="catalog-section">
      <h3>{config.title}</h3>
      {screen.kind === "browse" && (
        <>
          <div className="filters catalog-actions">
            {tree && (
              <>
                <button
                  type="button"
                  aria-pressed={mode === "tree"}
                  onClick={() => setMode("tree")}
                >
                  Дерево
                </button>
                <button
                  type="button"
                  aria-pressed={mode === "table"}
                  onClick={() => setMode("table")}
                >
                  Таблица
                </button>
              </>
            )}
            {canWrite && (
              <button type="button" onClick={() => setScreen({ kind: "new" })}>
                {config.add}
              </button>
            )}
          </div>
          {tree && mode === "tree" ? (
            <CatalogTree {...props} resource={resource} open={open} />
          ) : (
            <CatalogTable {...props} open={open} />
          )}
        </>
      )}
      {screen.kind === "detail" && (
        <CatalogDetail
          key={screen.id}
          {...props}
          id={screen.id}
          onBack={browse}
          onEdit={(entry) => setScreen({ kind: "edit", entry })}
        />
      )}
      {screen.kind === "new" && <CatalogForm {...props} onSaved={open} onCancel={browse} />}
      {screen.kind === "edit" && (
        <CatalogForm
          {...props}
          entry={screen.entry}
          onSaved={open}
          onCancel={() => open(screen.entry.id)}
        />
      )}
    </section>
  );
}

function focusHeading(node: HTMLHeadingElement | null) {
  node?.focus();
}

function CatalogDetail({
  id,
  orgId,
  resource,
  canWrite,
  onAccessLost,
  onBack,
  onEdit,
}: ResourceScope & {
  id: string;
  onBack: () => void;
  onEdit: (entry: CatalogEntry) => void;
}) {
  const load = useCallback(
    (signal: AbortSignal) => catalogApi.detail(resource, orgId, id, signal),
    [resource, orgId, id],
  );
  const query = useCatalogRead(load, orgId, onAccessLost);
  const [confirm, setConfirm] = useState(false);
  const archive = useAction(() => {
    setConfirm(false);
    query.reload();
  });
  const entry = query.data;
  return (
    <div className="catalog-card">
      <button type="button" onClick={onBack} disabled={archive.busy}>
        К списку
      </button>
      {entry ? (
        <>
          <h4 tabIndex={-1} ref={focusHeading}>
            {entry.name}
          </h4>
          <CatalogFacts entry={entry} />
          {canWrite && !entry.archived_at && (
            <div className="filters">
              <button type="button" onClick={() => onEdit(entry)} disabled={archive.busy}>
                Редактировать
              </button>
              <button type="button" onClick={() => setConfirm(true)} disabled={confirm}>
                Архивировать
              </button>
            </div>
          )}
          {confirm && (
            <div className="feedback">
              <p>
                Архивная запись останется доступной для просмотра. Активные зависимости блокируют
                архивацию.
              </p>
              <ActionError error={archive.error} />
              <div className="filters">
                <button
                  type="button"
                  disabled={archive.busy}
                  onClick={() => void archive.run(() => catalogApi.archive(resource, orgId, id))}
                >
                  Подтвердить архивацию
                </button>
                <button type="button" disabled={archive.busy} onClick={() => setConfirm(false)}>
                  Отмена
                </button>
              </div>
            </div>
          )}
        </>
      ) : (
        <Loading error={query.error} reload={query.reload} />
      )}
    </div>
  );
}

function CatalogFacts({ entry }: { entry: CatalogEntry }) {
  return (
    <dl className="catalog-facts">
      <dt>Состояние</dt>
      <dd>{entry.archived_at ? "В архиве" : "Активная"}</dd>
      {"code" in entry && (
        <>
          <dt>Код</dt>
          <dd>{entry.code}</dd>
        </>
      )}
      {"parent" in entry && (
        <>
          <dt>Родитель</dt>
          <dd>{entry.parent_name ?? "Корневой узел"}</dd>
        </>
      )}
      {"kind" in entry && (
        <>
          <dt>Вид места</dt>
          <dd>{locationKinds[entry.kind]}</dd>
          <dt>Хранение</dt>
          <dd>{entry.can_store ? "Разрешено" : "Запрещено"}</dd>
        </>
      )}
      {"category_name" in entry && (
        <>
          <dt>Категория</dt>
          <dd>{entry.category_name}</dd>
        </>
      )}
      {"sku" in entry && (
        <>
          <dt>SKU</dt>
          <dd>{entry.sku}</dd>
          <dt>Номер модели</dt>
          <dd>{entry.model_no || "—"}</dd>
          <dt>Тип техники</dt>
          <dd>{entry.item_type_name}</dd>
          <dt>Производитель</dt>
          <dd>{entry.manufacturer_name ?? "—"}</dd>
          <dt>Режим учёта</dt>
          <dd>{trackingModes[entry.tracking_mode]}</dd>
          <dt>Единица учёта</dt>
          <dd>шт.</dd>
          {entry.description && (
            <>
              <dt>Описание</dt>
              <dd className="catalog-description">{entry.description}</dd>
            </>
          )}
        </>
      )}
    </dl>
  );
}

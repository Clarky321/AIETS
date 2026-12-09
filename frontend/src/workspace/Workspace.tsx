import { useCallback, useState } from "react";
import type { ReactNode } from "react";

import { ApiError, api } from "../api/workspace";
import type { Access, User } from "../api/workspace";
import { DepartmentsPanel, EmployeesPanel } from "./People";
import { AuditPanel, MembersPanel, PlatformPanel } from "./Administration";
import { CatalogPanel, LocationsPanel } from "./catalog/CatalogPanel";
import { ActionError, Loading, roles, useAction, useRead } from "./shared";

export function Workspace({
  user,
  onLogin,
  onLogout,
  renderSignIn,
}: {
  user: User;
  onLogin: (user: User) => void;
  onLogout: () => void;
  renderSignIn: (onLogin: (user: User) => void) => ReactNode;
}) {
  const available = useRead(api.organizations);
  const { reload } = available;
  const logout = useAction(onLogout);
  const [orgId, setOrgId] = useState("");
  const [search, setSearch] = useState("");
  const [showPlatform, setShowPlatform] = useState(false);
  const [notice, setNotice] = useState("");
  const access = available.data?.find((item) => item.organization.id === orgId);
  const lostAccess = useCallback(() => {
    setOrgId("");
    setSearch("");
    setNotice("Доступ к организации изменился. Выберите доступную организацию.");
    reload();
  }, [reload]);
  const expired =
    available.error instanceof ApiError && [401, 403].includes(available.error.status);

  if (expired)
    return (
      <>
        <header className="topbar">
          <div className="shell">IT Asset Manager</div>
        </header>
        <main className="shell">
          <p role="alert">Сессия истекла. Войдите снова.</p>
          {renderSignIn((next) => {
            setOrgId("");
            setSearch("");
            setShowPlatform(false);
            available.reload();
            onLogin(next);
          })}
        </main>
      </>
    );

  const options = available.data?.filter(
    ({ organization }) =>
      organization.id === orgId ||
      organization.name.toLocaleLowerCase("ru").includes(search.toLocaleLowerCase("ru")),
  );

  return (
    <>
      <header className="topbar">
        <div className="workspace-shell toolbar">
          <strong>IT Asset Manager</strong>
          <div className="session">
            <span>{user.username}</span>
            <button
              type="button"
              disabled={logout.busy}
              onClick={() => void logout.run(api.logout)}
            >
              Выйти
            </button>
          </div>
        </div>
      </header>
      <main className="workspace-shell workspace">
        <ActionError error={logout.error} />
        <div className="switcher" aria-label="Рабочее пространство">
          <div className="filters">
            <label>
              Поиск организации
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
            <label>
              Организация
              <select
                value={access?.organization.id ?? ""}
                onChange={(event) => {
                  setOrgId(event.target.value);
                  setShowPlatform(false);
                  setNotice("");
                  setSearch("");
                }}
              >
                <option value="">Выберите организацию</option>
                {options?.map(({ organization }) => (
                  <option value={organization.id} key={organization.id}>
                    {organization.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {user.is_platform_admin && (
            <button
              type="button"
              aria-pressed={showPlatform}
              onClick={() => {
                setShowPlatform((previous) => !previous);
                setNotice("");
              }}
            >
              Управление организациями
            </button>
          )}
        </div>
        {notice && (
          <p role="alert" className="feedback">
            {notice}
          </p>
        )}
        {showPlatform ? (
          <PlatformPanel refreshAccess={available.reload} />
        ) : access ? (
          <OrganizationWorkspace
            key={access.organization.id}
            access={access}
            user={user}
            onAccessLost={lostAccess}
          />
        ) : available.data ? (
          <section className="panel">
            <h1>Выберите организацию</h1>
            {!available.data.length && <p>У вас пока нет доступа ни к одной организации.</p>}
          </section>
        ) : (
          <Loading error={available.error} reload={available.reload} />
        )}
      </main>
    </>
  );
}

function OrganizationWorkspace({
  access,
  user,
  onAccessLost,
}: {
  access: Access;
  user: User;
  onAccessLost: () => void;
}) {
  const [tab, setTab] = useState("employees");
  const orgId = access.organization.id;
  const canWrite = access.permissions.includes("people.write");
  const canReadCatalog = access.permissions.includes("catalog.read");
  const canWriteCatalog = access.permissions.includes("catalog.write");
  const canManage = access.permissions.includes("membership.manage");
  const canAudit = access.permissions.includes("audit.read");
  return (
    <>
      <div className="workspace-heading">
        <h1>{access.organization.name}</h1>
        <p>{roles[access.role]}</p>
      </div>
      <nav className="workspace-nav" aria-label="Разделы организации">
        <button
          type="button"
          aria-pressed={tab === "employees"}
          onClick={() => setTab("employees")}
        >
          Сотрудники
        </button>
        <button
          type="button"
          aria-pressed={tab === "departments"}
          onClick={() => setTab("departments")}
        >
          Подразделения
        </button>
        {canReadCatalog && (
          <>
            <button
              type="button"
              aria-pressed={tab === "locations"}
              onClick={() => setTab("locations")}
            >
              Места хранения
            </button>
            <button
              type="button"
              aria-pressed={tab === "catalog"}
              onClick={() => setTab("catalog")}
            >
              Каталог
            </button>
          </>
        )}
        {canManage && (
          <button type="button" aria-pressed={tab === "members"} onClick={() => setTab("members")}>
            Участники
          </button>
        )}
        {canAudit && (
          <button type="button" aria-pressed={tab === "audit"} onClick={() => setTab("audit")}>
            Аудит
          </button>
        )}
      </nav>
      {tab === "employees" && (
        <EmployeesPanel orgId={orgId} canWrite={canWrite} onAccessLost={onAccessLost} />
      )}
      {tab === "departments" && (
        <DepartmentsPanel orgId={orgId} canWrite={canWrite} onAccessLost={onAccessLost} />
      )}
      {tab === "locations" && canReadCatalog && (
        <LocationsPanel orgId={orgId} canWrite={canWriteCatalog} onAccessLost={onAccessLost} />
      )}
      {tab === "catalog" && canReadCatalog && (
        <CatalogPanel orgId={orgId} canWrite={canWriteCatalog} onAccessLost={onAccessLost} />
      )}
      {tab === "members" && canManage && (
        <MembersPanel orgId={orgId} user={user} onAccessLost={onAccessLost} />
      )}
      {tab === "audit" && canAudit && (
        <AuditPanel
          orgId={orgId}
          timezone={access.organization.timezone}
          onAccessLost={onAccessLost}
        />
      )}
    </>
  );
}

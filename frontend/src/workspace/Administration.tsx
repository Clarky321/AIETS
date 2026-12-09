import type { FormEvent } from "react";

import { api } from "../api/workspace";
import type { Member, Role, User } from "../api/workspace";
import {
  ActionError,
  Filters,
  Loading,
  Pages,
  RoleSelect,
  Table,
  useAction,
  usePages,
  useRead,
} from "./shared";

export function PlatformPanel({ refreshAccess }: { refreshAccess: () => void }) {
  const orgs = useRead(api.platform);
  const action = useAction(() => {
    orgs.reload();
    refreshAccess();
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    void action.run(
      () =>
        api.createOrg({
          slug: String(values.get("slug")),
          name: String(values.get("name")),
          timezone: String(values.get("timezone")),
          initial_admin_username: String(values.get("admin")),
        }),
      () => form.reset(),
    );
  }
  return (
    <section className="panel">
      <h1>Управление организациями</h1>
      <form className="fields form-grid" onSubmit={submit}>
        <label>
          Название <input name="name" required maxLength={180} />
        </label>
        <label>
          Код организации{" "}
          <input
            name="slug"
            required
            maxLength={80}
            pattern="[a-z0-9]+(?:-[a-z0-9]+)*"
            title="Строчные латинские буквы, цифры и дефисы"
          />
        </label>
        <label>
          Часовой пояс{" "}
          <input name="timezone" required maxLength={64} defaultValue="Europe/Moscow" />
        </label>
        <label>
          Имя первого администратора <input name="admin" required maxLength={150} />
        </label>
        <button className="primary" disabled={action.busy}>
          Создать организацию
        </button>
      </form>
      <ActionError error={action.error} />
      {orgs.data ? (
        orgs.data.length ? (
          <Table headings={["Название", "Код", "Состояние", "Действия"]}>
            {orgs.data.map((org) => (
              <tr key={org.id}>
                <td>{org.name}</td>
                <td>{org.slug}</td>
                <td>{org.is_active ? "Активна" : "В архиве"}</td>
                <td>
                  {org.is_active && (
                    <button
                      type="button"
                      disabled={action.busy}
                      aria-label={"Архивировать " + org.name}
                      onClick={() => {
                        if (
                          window.confirm(
                            "Архивировать организацию «" +
                              org.name +
                              "»? Доступ к ней будет закрыт.",
                          )
                        ) {
                          void action.run(() => api.archiveOrg(org.id));
                        }
                      }}
                    >
                      Архивировать
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </Table>
        ) : (
          <p>Организаций пока нет.</p>
        )
      ) : (
        <Loading error={orgs.error} reload={orgs.reload} />
      )}
    </section>
  );
}

function MemberRow({
  member,
  user,
  orgId,
  refresh,
  recheckAccess,
}: {
  member: Member;
  user: User;
  orgId: string;
  refresh: () => void;
  recheckAccess: () => void;
}) {
  const action = useAction(refresh);
  const own = member.user === user.id;
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const isActive = values.has("active");
    const role = own ? undefined : (values.get("role") as Role);
    void action.run(
      () => api.editMember(orgId, member.id, { is_active: isActive, role }),
      () => {
        if (own && !isActive) recheckAccess();
      },
    );
  }
  return (
    <tr>
      <td>
        {member.username}
        {own && " (вы)"}
      </td>
      <td>
        <form className="inline-form" onSubmit={submit}>
          <label>
            Роль <RoleSelect value={member.role} disabled={own} />
          </label>
          <label className="check">
            <input name="active" type="checkbox" defaultChecked={member.is_active} /> Активно
          </label>
          <button disabled={action.busy} aria-label={"Сохранить участника " + member.username}>
            Сохранить
          </button>
        </form>
        <ActionError error={action.error} />
      </td>
    </tr>
  );
}

export function MembersPanel({
  orgId,
  user,
  onAccessLost,
}: {
  orgId: string;
  user: User;
  onAccessLost: () => void;
}) {
  const query = usePages(orgId, api.members, onAccessLost);
  const action = useAction(query.refresh);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    void action.run(
      () =>
        api.addMember(orgId, {
          username: String(values.get("username")),
          role: values.get("role") as Role,
        }),
      () => form.reset(),
    );
  }
  return (
    <section className="panel">
      <h2>Участники</h2>
      <form className="inline-form" onSubmit={submit}>
        <label>
          Имя пользователя <input name="username" required maxLength={150} />
        </label>
        <label>
          Роль нового участника <RoleSelect />
        </label>
        <button className="primary" disabled={action.busy}>
          Добавить участника
        </button>
      </form>
      <ActionError error={action.error} />
      <Filters onSubmit={query.filter} />
      {query.data ? (
        <>
          {query.data.results.length ? (
            <Table headings={["Учётная запись", "Роль и доступ"]}>
              {query.data.results.map((member) => (
                <MemberRow
                  member={member}
                  user={user}
                  orgId={orgId}
                  refresh={query.refresh}
                  recheckAccess={onAccessLost}
                  key={member.id}
                />
              ))}
            </Table>
          ) : (
            <p>Участники не найдены.</p>
          )}
          <Pages result={query.data} page={query.page} setPage={query.setPage} />
        </>
      ) : (
        <Loading error={query.error} reload={query.refresh} />
      )}
    </section>
  );
}

const eventLabels: Record<string, string> = {
  "catalog.created": "Запись справочника создана",
  "catalog.changed": "Запись справочника изменена",
  "catalog.archived": "Запись справочника архивирована",
  "membership.created": "Участник добавлен",
  "membership.changed": "Доступ участника изменён",
  "department.created": "Подразделение создано",
  "department.changed": "Подразделение изменено",
  "department.archived": "Подразделение архивировано",
  "employee.created": "Сотрудник добавлен",
  "employee.changed": "Карточка сотрудника изменена",
};

export function AuditPanel({
  orgId,
  timezone,
  onAccessLost,
}: {
  orgId: string;
  timezone?: string;
  onAccessLost: () => void;
}) {
  const query = usePages(orgId, api.audit, onAccessLost);
  const format = new Intl.DateTimeFormat("ru", {
    timeZone: timezone ?? "UTC",
    dateStyle: "short",
    timeStyle: "short",
  });
  return (
    <section className="panel">
      <h2>Журнал аудита</h2>
      <Filters onSubmit={query.filter} />
      {query.data ? (
        <>
          {query.data.results.length ? (
            <Table headings={["Время", "Событие", "Запись", "Инициатор"]}>
              {query.data.results.map((item) => (
                <tr key={item.id}>
                  <td>{format.format(new Date(item.occurred_at))}</td>
                  <td>{eventLabels[item.action] ?? item.action}</td>
                  <td className="identifier">{item.target_id ?? "—"}</td>
                  <td className="identifier">{item.actor ?? "—"}</td>
                </tr>
              ))}
            </Table>
          ) : (
            <p>Событий пока нет.</p>
          )}
          <Pages result={query.data} page={query.page} setPage={query.setPage} />
        </>
      ) : (
        <Loading error={query.error} reload={query.refresh} />
      )}
    </section>
  );
}

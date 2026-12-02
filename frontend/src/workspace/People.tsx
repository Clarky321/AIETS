import { useState } from "react";
import type { FormEvent } from "react";

import { api } from "../api/workspace";
import type { Department, Employee } from "../api/workspace";
import { ActionError, Filters, Loading, Pages, Table, useAction, usePages } from "./shared";

type PanelProps = { orgId: string; canWrite: boolean; onAccessLost: () => void };

function DepartmentSelect({
  orgId,
  selected,
  omit,
  label,
  onAccessLost,
}: {
  orgId: string;
  selected?: string | null;
  omit?: string;
  label: string;
  onAccessLost: () => void;
}) {
  const query = usePages(orgId, api.departments, onAccessLost);
  const [selectedId, setSelectedId] = useState(selected ?? "");
  const [selectedName, setSelectedName] = useState("");
  const rows = query.data?.results.filter((row) => row.id !== omit) ?? [];
  const visible = rows.some((row) => row.id === selectedId);
  return (
    <div className="reference-field">
      <label>
        {label}
        <select
          name="department_id"
          value={selectedId}
          onChange={(event) => {
            setSelectedId(event.target.value);
            setSelectedName(event.target.selectedOptions[0]?.textContent ?? "");
          }}
        >
          <option value="">Не выбрано</option>
          {!visible && selectedId && (
            <option value={selectedId}>{selectedName || "Текущее подразделение"}</option>
          )}
          {rows.map((row) => (
            <option key={row.id} value={row.id}>
              {row.name}
            </option>
          ))}
        </select>
      </label>
      {query.error ? (
        <Loading error={query.error} reload={query.refresh} />
      ) : query.data ? (
        <Pages result={query.data} page={query.page} setPage={query.setPage} />
      ) : (
        <p>Загрузка подразделений…</p>
      )}
    </div>
  );
}

function EmployeeForm({
  orgId,
  employee,
  onDone,
  onCancel,
  onAccessLost,
}: {
  orgId: string;
  employee?: Employee;
  onDone: () => void;
  onCancel: () => void;
  onAccessLost: () => void;
}) {
  const action = useAction(onDone);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const department = String(values.get("department_id") ?? "") || null;
    const fields = {
      display_name: String(values.get("name")),
      employee_code: String(values.get("code")).trim() || null,
      email: String(values.get("email")),
      work_contact: String(values.get("contact")),
    };
    void action.run(() =>
      employee
        ? api.editEmployee(orgId, employee.id, {
            ...fields,
            is_active: values.has("active"),
            department: department === (employee.department ?? null) ? undefined : department,
          })
        : api.addEmployee(orgId, { ...fields, department }),
    );
  }
  return (
    <form className="fields form-grid editor" onSubmit={submit}>
      <h3>{employee ? "Карточка сотрудника" : "Новый сотрудник"}</h3>
      <label>
        Имя сотрудника{" "}
        <input name="name" required maxLength={180} defaultValue={employee?.display_name} />
      </label>
      <label>
        Табельный номер{" "}
        <input name="code" maxLength={40} defaultValue={employee?.employee_code ?? ""} />
      </label>
      <label>
        Рабочий email{" "}
        <input name="email" type="email" maxLength={254} defaultValue={employee?.email} />
      </label>
      <label>
        Рабочий контакт{" "}
        <input name="contact" maxLength={120} defaultValue={employee?.work_contact} />
      </label>
      <DepartmentSelect
        label="Подразделение сотрудника"
        orgId={orgId}
        selected={employee?.department}
        onAccessLost={onAccessLost}
      />
      {employee && (
        <label className="check">
          <input type="checkbox" name="active" defaultChecked={employee.is_active} /> Активен
        </label>
      )}
      <ActionError error={action.error} />
      <div className="row-actions">
        <button className="primary" disabled={action.busy}>
          Сохранить сотрудника
        </button>
        <button type="button" onClick={onCancel} disabled={action.busy}>
          Отмена
        </button>
      </div>
    </form>
  );
}

export function EmployeesPanel({ orgId, canWrite, onAccessLost }: PanelProps) {
  const query = usePages(orgId, api.employees, onAccessLost);
  const [editing, setEditing] = useState<Employee | "new">();
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Сотрудники</h2>
        {canWrite && !editing && (
          <button type="button" className="primary" onClick={() => setEditing("new")}>
            Добавить сотрудника
          </button>
        )}
      </div>
      {canWrite && editing && (
        <EmployeeForm
          key={editing === "new" ? "new" : editing.id}
          orgId={orgId}
          employee={editing === "new" ? undefined : editing}
          onDone={() => {
            setEditing(undefined);
            query.refresh();
          }}
          onCancel={() => setEditing(undefined)}
          onAccessLost={onAccessLost}
        />
      )}
      <Filters onSubmit={query.filter} states />
      {query.data ? (
        <>
          {query.data.results.length ? (
            <Table
              headings={[
                "Имя",
                "Табельный номер",
                "Подразделение",
                "Контакты",
                "Состояние",
                ...(canWrite ? ["Действия"] : []),
              ]}
            >
              {query.data.results.map((employee) => (
                <tr key={employee.id}>
                  <td>{employee.display_name}</td>
                  <td>{employee.employee_code ?? "—"}</td>
                  <td>{employee.department_name ?? "—"}</td>
                  <td>
                    {[employee.email, employee.work_contact].filter(Boolean).join(" · ") || "—"}
                  </td>
                  <td>{employee.is_active ? "Активен" : "Неактивен"}</td>
                  {canWrite && (
                    <td>
                      <button
                        type="button"
                        aria-label={"Редактировать " + employee.display_name}
                        onClick={() => setEditing(employee)}
                      >
                        Редактировать
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </Table>
          ) : (
            <p>Сотрудники не найдены.</p>
          )}
          <Pages result={query.data} page={query.page} setPage={query.setPage} />
        </>
      ) : (
        <Loading error={query.error} reload={query.refresh} />
      )}
    </section>
  );
}

function DepartmentForm({
  orgId,
  department,
  onDone,
  onCancel,
  onAccessLost,
}: {
  orgId: string;
  department?: Department;
  onDone: () => void;
  onCancel: () => void;
  onAccessLost: () => void;
}) {
  const action = useAction(onDone);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const fields = {
      name: String(values.get("name")),
      code: String(values.get("code")),
      parent: String(values.get("department_id") ?? "") || null,
    };
    void action.run(() =>
      department
        ? api.editDepartment(orgId, department.id, fields)
        : api.addDepartment(orgId, fields),
    );
  }
  return (
    <form className="fields form-grid editor" onSubmit={submit}>
      <h3>{department ? "Карточка подразделения" : "Новое подразделение"}</h3>
      <label>
        Название подразделения{" "}
        <input name="name" required maxLength={180} defaultValue={department?.name} />
      </label>
      <label>
        Код подразделения{" "}
        <input name="code" required maxLength={40} defaultValue={department?.code} />
      </label>
      <DepartmentSelect
        label="Родительское подразделение"
        orgId={orgId}
        selected={department?.parent}
        omit={department?.id}
        onAccessLost={onAccessLost}
      />
      <ActionError error={action.error} />
      <div className="row-actions">
        <button className="primary" disabled={action.busy}>
          Сохранить подразделение
        </button>
        <button type="button" onClick={onCancel} disabled={action.busy}>
          Отмена
        </button>
      </div>
    </form>
  );
}

export function DepartmentsPanel({ orgId, canWrite, onAccessLost }: PanelProps) {
  const query = usePages(orgId, api.departments, onAccessLost);
  const archive = useAction(query.refresh);
  const [editing, setEditing] = useState<Department | "new">();
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Подразделения</h2>
        {canWrite && !editing && (
          <button type="button" className="primary" onClick={() => setEditing("new")}>
            Добавить подразделение
          </button>
        )}
      </div>
      {canWrite && editing && (
        <DepartmentForm
          key={editing === "new" ? "new" : editing.id}
          orgId={orgId}
          department={editing === "new" ? undefined : editing}
          onDone={() => {
            setEditing(undefined);
            query.refresh();
          }}
          onCancel={() => setEditing(undefined)}
          onAccessLost={onAccessLost}
        />
      )}
      <ActionError error={archive.error} />
      <Filters onSubmit={query.filter} states />
      {query.data ? (
        <>
          {query.data.results.length ? (
            <Table headings={["Название", "Код", "Состояние", ...(canWrite ? ["Действия"] : [])]}>
              {query.data.results.map((department) => (
                <tr key={department.id}>
                  <td>{department.name}</td>
                  <td>{department.code}</td>
                  <td>{department.archived_at ? "В архиве" : "Активно"}</td>
                  {canWrite && (
                    <td>
                      {!department.archived_at && (
                        <div className="row-actions">
                          <button
                            type="button"
                            aria-label={"Редактировать " + department.name}
                            onClick={() => setEditing(department)}
                          >
                            Редактировать
                          </button>
                          <button
                            type="button"
                            aria-label={"Архивировать " + department.name}
                            disabled={archive.busy}
                            onClick={() => {
                              if (
                                window.confirm(
                                  "Архивировать подразделение «" + department.name + "»?",
                                )
                              ) {
                                void archive.run(() => api.archiveDepartment(orgId, department.id));
                              }
                            }}
                          >
                            Архивировать
                          </button>
                        </div>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </Table>
          ) : (
            <p>Подразделения не найдены.</p>
          )}
          <Pages result={query.data} page={query.page} setPage={query.setPage} />
        </>
      ) : (
        <Loading error={query.error} reload={query.refresh} />
      )}
    </section>
  );
}

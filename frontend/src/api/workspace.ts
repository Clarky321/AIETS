import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

type Schemas = components["schemas"];
export type User = Schemas["SessionUser"];
export type Access = Schemas["OrganizationAccess"];
export type Role = Schemas["RoleEnum"];
export type Employee = Schemas["EmployeeOutput"];
export type Department = Schemas["DepartmentOutput"];
export type Member = Schemas["MembershipOutput"];
export type Audit = Schemas["AuditEventOutput"];
export type State = "active" | "inactive" | "all";
export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };
export type Search = { page?: number; page_size?: number; search?: string; state?: State };

export const client = createClient<paths>({
  baseUrl: window.location.origin,
  fetch: (request) =>
    globalThis.fetch(
      new Request(request, {
        signal: AbortSignal.any([request.signal, AbortSignal.timeout(12_000)]),
      }),
    ),
  credentials: "same-origin",
  cache: "no-store",
});

export class ApiError extends Error {
  constructor(
    public status: number,
    public payload: unknown,
  ) {
    super("API request failed");
  }
}

function ensure(result: { response: Response; error?: unknown }) {
  if (!result.response.ok) throw new ApiError(result.response.status, result.error);
}

export function value<T>(result: { data?: T; error?: unknown; response: Response }): T {
  ensure(result);
  if (result.data === undefined) throw new Error("Missing API response");
  return result.data;
}

export async function csrf(): Promise<Record<string, string>> {
  const { csrf_token } = value(await client.GET("/api/v1/auth/csrf"));
  return { "X-CSRFToken": csrf_token };
}

export const api = {
  async me(signal: AbortSignal) {
    return value(await client.GET("/api/v1/auth/me", { signal }));
  },
  async login(body: Schemas["LoginInput"]) {
    return value(await client.POST("/api/v1/auth/login", { body, headers: await csrf() }));
  },
  async logout() {
    ensure(await client.POST("/api/v1/auth/logout", { headers: await csrf() }));
  },
  async organizations(signal: AbortSignal) {
    return value(await client.GET("/api/v1/organizations", { signal }));
  },
  async platform(signal: AbortSignal) {
    return value(await client.GET("/api/v1/platform/organizations", { signal }));
  },
  async createOrg(body: Schemas["NewOrganization"]) {
    return value(
      await client.POST("/api/v1/platform/organizations", { body, headers: await csrf() }),
    );
  },
  async archiveOrg(org_id: string) {
    return value(
      await client.POST("/api/v1/platform/organizations/{org_id}/archive", {
        params: { path: { org_id } },
        headers: await csrf(),
      }),
    );
  },
  async members(org_id: string, query: Search, signal: AbortSignal) {
    return value(
      await client.GET("/api/v1/organizations/{org_id}/memberships", {
        params: { path: { org_id }, query },
        signal,
      }),
    );
  },
  async addMember(org_id: string, body: Schemas["NewMembership"]) {
    return value(
      await client.POST("/api/v1/organizations/{org_id}/memberships", {
        params: { path: { org_id } },
        body,
        headers: await csrf(),
      }),
    );
  },
  async editMember(org_id: string, membership_id: string, body: Schemas["PatchedEditMembership"]) {
    return value(
      await client.PATCH("/api/v1/organizations/{org_id}/memberships/{membership_id}", {
        params: { path: { org_id, membership_id } },
        body,
        headers: await csrf(),
      }),
    );
  },
  async employees(org_id: string, query: Search, signal: AbortSignal) {
    return value(
      await client.GET("/api/v1/organizations/{org_id}/employees", {
        params: { path: { org_id }, query },
        signal,
      }),
    );
  },
  async addEmployee(org_id: string, body: Schemas["NewEmployee"]) {
    return value(
      await client.POST("/api/v1/organizations/{org_id}/employees", {
        params: { path: { org_id } },
        body,
        headers: await csrf(),
      }),
    );
  },
  async editEmployee(org_id: string, employee_id: string, body: Schemas["PatchedEditEmployee"]) {
    return value(
      await client.PATCH("/api/v1/organizations/{org_id}/employees/{employee_id}", {
        params: { path: { org_id, employee_id } },
        body,
        headers: await csrf(),
      }),
    );
  },
  async departments(org_id: string, query: Search, signal: AbortSignal) {
    return value(
      await client.GET("/api/v1/organizations/{org_id}/departments", {
        params: { path: { org_id }, query },
        signal,
      }),
    );
  },
  async addDepartment(org_id: string, body: Schemas["NewDepartment"]) {
    return value(
      await client.POST("/api/v1/organizations/{org_id}/departments", {
        params: { path: { org_id } },
        body,
        headers: await csrf(),
      }),
    );
  },
  async editDepartment(
    org_id: string,
    department_id: string,
    body: Schemas["PatchedEditDepartment"],
  ) {
    return value(
      await client.PATCH("/api/v1/organizations/{org_id}/departments/{department_id}", {
        params: { path: { org_id, department_id } },
        body,
        headers: await csrf(),
      }),
    );
  },
  async archiveDepartment(org_id: string, department_id: string) {
    return value(
      await client.POST("/api/v1/organizations/{org_id}/departments/{department_id}/archive", {
        params: { path: { org_id, department_id } },
        headers: await csrf(),
      }),
    );
  },
  async audit(org_id: string, query: Search, signal: AbortSignal) {
    return value(
      await client.GET("/api/v1/organizations/{org_id}/audit-events", {
        params: { path: { org_id }, query },
        signal,
      }),
    );
  },
};

const errors: Record<string, string> = {
  "This value is already in use in this organization.":
    "Такое значение уже используется в организации.",
  "Select an active entry in this organization.": "Выберите активную запись этой организации.",
  "A hierarchy cannot contain cycles.":
    "Запись не может быть родителем самой себе или своему предку.",
  "Archive or move active dependent entries first.":
    "Сначала перенесите или архивируйте активные зависимые записи.",
  "Invalid username or password.": "Неверное имя пользователя или пароль.",
  "An active organization administrator must remain.":
    "В организации должен остаться активный администратор.",
  "You cannot change your own role.": "Свою роль может изменить другой администратор.",
  "This account already has a membership.":
    "Учётная запись уже добавлена. Измените существующее членство.",
  "An active account with this username is required.":
    "Введите имя существующей активной учётной записи.",
  "The user account is disabled.": "Учётная запись отключена.",
  "This slug is already in use.": "Этот код организации уже используется.",
  "Provide a valid IANA timezone.": "Укажите часовой пояс IANA, например Europe/Moscow.",
  "This department code is already in use.": "Код подразделения уже используется.",
  "This employee code is already in use.": "Табельный номер уже используется.",
  "Select an active department in this organization.":
    "Выберите активное подразделение этой организации.",
  "Select an active department before reactivation.":
    "Перед активацией выберите действующее подразделение.",
  "A department hierarchy cannot contain cycles.":
    "Подразделение не может находиться в собственном дереве.",
  "Move active child departments and employees first.":
    "Сначала перенесите активных сотрудников и дочерние подразделения.",
};

export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return "Действие недоступно. Проверьте права или войдите снова.";
    if (error.status === 404) return "Запись недоступна или список изменился.";
    if (error.status === 429) return "Слишком много попыток. Повторите позже.";
    if (error.status === 400) {
      if (error.payload && typeof error.payload === "object") {
        for (const field of Object.values(error.payload).flat()) {
          if (typeof field === "string" && errors[field]) return errors[field];
        }
      }
      return "Проверьте значения полей.";
    }
  }
  return "Запрос не выполнен. Повторите попытку.";
}

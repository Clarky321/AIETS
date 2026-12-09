import type { Page } from "@playwright/test";
import { randomBytes } from "node:crypto";

import { isolatedFixture } from "./compose";
import { expect, test } from "./fixtures";

const password = randomBytes(24).toString("base64url");
const a = "7ЦВЕТОВ";
const b = "7ЦВЕТОВ-ДЕКОР";

test.beforeAll(({ baseURL }) => {
  const compose = isolatedFixture(baseURL, "backend");
  // The password travels in exec's environment and is never part of shell input or a trace.
  process.env.AIETS_QA_PASSWORD = password;
  const fixture = [
    "import os",
    "from django.core.management import call_command",
    "from apps.accounts.models import User",
    "from apps.organizations.models import Organization, Membership, Role",
    "pw = os.environ['AIETS_QA_PASSWORD']",
    "def account(name, platform=False):",
    "    user, _ = User.objects.get_or_create(username=name, defaults={'is_platform_admin': platform})",
    "    user.set_password(pw)",
    "    user.save(update_fields=['password'])",
    "    return user",
    "account('qa-platform', True)",
    "admin = account('qa-admin')",
    "viewer = account('qa-viewer')",
    "dual = account('qa-dual')",
    "call_command('seed_demo')",
    "org_a = Organization.objects.get(slug='demo-7cvetov')",
    "org_b = Organization.objects.get(slug='demo-7cvetov-decor')",
    "Membership.objects.get_or_create(organization=org_a, user=admin, defaults={'role': Role.ORG_ADMIN})",
    "Membership.objects.get_or_create(organization=org_a, user=viewer, defaults={'role': Role.VIEWER})",
    "Membership.objects.get_or_create(organization=org_a, user=dual, defaults={'role': Role.OPERATOR})",
    "Membership.objects.get_or_create(organization=org_b, user=dual, defaults={'role': Role.OPERATOR})",
  ].join("\n");
  try {
    compose(
      "exec",
      "-T",
      "-e",
      "AIETS_QA_PASSWORD",
      "-e",
      "AIETS_ALLOW_DEMO_DATA=1",
      "backend",
      "python",
      "manage.py",
      "shell",
      "-c",
      fixture,
    );
  } finally {
    delete process.env.AIETS_QA_PASSWORD;
  }
});

async function login(page: Page, name: string) {
  await page.goto("/");
  await page.getByLabel("Имя пользователя", { exact: true }).fill(name);
  const input = page.getByLabel("Пароль", { exact: true });
  await expect(input).toBeVisible();
  await input.fill(password);
  await page.getByRole("button", { name: "Войти", exact: true }).click();
  await expect(page.getByRole("button", { name: "Выйти", exact: true })).toBeVisible();
}

async function selectOrganization(page: Page, name: string) {
  await page
    .getByRole("combobox", { name: "Организация", exact: true })
    .selectOption({ label: name });
  await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
}

test("platform creates a fourth organization and assigns its first administrator", async ({
  page,
}) => {
  await login(page, "qa-platform");
  await expect(page.getByText("У вас пока нет доступа ни к одной организации.")).toBeVisible();
  await page.getByRole("button", { name: "Управление организациями" }).click();
  await page.getByLabel("Название", { exact: true }).fill("Четвёртая тестовая организация");
  await page.getByLabel("Код организации").fill("qa-fourth");
  await page.getByLabel("Имя первого администратора").fill("qa-admin");
  await page.getByRole("button", { name: "Создать организацию" }).click();
  await expect(
    page.getByRole("cell", { name: "Четвёртая тестовая организация", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Выйти", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Вход в систему" })).toBeVisible();
  await login(page, "qa-admin");
  await selectOrganization(page, "Четвёртая тестовая организация");
  await expect(page.getByRole("button", { name: "Участники" })).toBeVisible();
});

test("AB clears filters and directory content when switching organizations", async ({ page }) => {
  await login(page, "qa-dual");
  await selectOrganization(page, a);
  await expect(page.getByText("Демо сотрудник 1.1")).toBeVisible();
  await page.getByLabel("Поиск", { exact: true }).fill("1.1");
  await page.getByRole("button", { name: "Найти" }).click();
  await expect(page.getByText("Демо сотрудник 1.2")).toHaveCount(0);
  await selectOrganization(page, b);
  await expect(page.getByText("Демо сотрудник 2.1")).toBeVisible();
  await expect(page.getByText("Демо сотрудник 1.1")).toHaveCount(0);
  await expect(page.getByLabel("Поиск", { exact: true })).toHaveValue("");
});

test("organization admin manages the directory and records access changes", async ({ page }) => {
  await login(page, "qa-admin");
  await selectOrganization(page, a);
  await page.getByRole("button", { name: "Подразделения" }).click();
  await page.getByRole("button", { name: "Добавить подразделение" }).click();
  await page.getByLabel("Название подразделения").fill("Учебное подразделение");
  await page.getByLabel("Код подразделения").fill("QA-TEAM");
  await page.getByRole("button", { name: "Сохранить подразделение" }).click();
  await expect(page.getByText("Учебное подразделение", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Сотрудники" }).click();
  await page.getByRole("button", { name: "Добавить сотрудника" }).click();
  await page.getByLabel("Имя сотрудника").fill("Синтетический работник");
  await page
    .getByRole("combobox", { name: "Подразделение сотрудника", exact: true })
    .selectOption({ label: "Учебное подразделение" });
  await page.getByRole("button", { name: "Сохранить сотрудника" }).click();
  await expect(
    page.getByRole("cell", { name: "Синтетический работник", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Редактировать Синтетический работник" }).click();
  await page.getByLabel("Активен", { exact: true }).uncheck();
  await page.getByRole("button", { name: "Сохранить сотрудника" }).click();
  await expect(page.getByRole("cell", { name: "Синтетический работник", exact: true })).toHaveCount(
    0,
  );
  await page.getByRole("button", { name: "Аудит" }).click();
  await expect(page.getByText("Карточка сотрудника изменена")).toBeVisible();
});

test("a Viewer loses access in an existing session when membership is revoked", async ({
  page,
  browser,
  baseURL,
}) => {
  await login(page, "qa-viewer");
  await selectOrganization(page, a);
  await expect(page.getByText("Демо сотрудник 1.1")).toBeVisible();
  await expect(page.getByRole("button", { name: "Добавить сотрудника" })).toHaveCount(0);
  const context = await browser.newContext({ baseURL });
  try {
    const admin = await context.newPage();
    await login(admin, "qa-admin");
    await selectOrganization(admin, a);
    await admin.getByRole("button", { name: "Участники" }).click();
    const row = admin.getByRole("row").filter({ hasText: "qa-viewer" });
    await row.getByRole("checkbox", { name: "Активно" }).uncheck();
    await row.getByRole("button", { name: "Сохранить участника qa-viewer" }).click();
    const confirm = row.getByRole("checkbox", { name: "Активно" });
    await expect(confirm).not.toBeChecked();
    await expect
      .poll(async () => {
        const session = await page.request.get("/api/v1/organizations");
        return (await session.json()).length;
      })
      .toBe(0);
    await page.getByRole("button", { name: "Найти" }).click();
    await expect(page.getByText("Доступ к организации изменился.", { exact: false })).toBeVisible();
    await expect(page.getByText("Демо сотрудник 1.1")).toHaveCount(0);
  } finally {
    await context.close();
  }
});

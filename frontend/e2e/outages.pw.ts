import type { Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

import { expect, test } from "./fixtures";

type Service = "db" | "backend";
const readiness = "/api/v1/health/ready";

function isolatedFixture(baseURL: string | undefined, service: Service) {
  const project = process.env.AIETS_E2E_PROJECT;
  const envFile = process.env.AIETS_E2E_ENV;
  if (!project || !/^aiets-verify-[0-9a-f]{12}$/.test(project) || !envFile) {
    throw new Error("Run the outage project through scripts/project.py test --group e2e.");
  }

  const root = resolve(import.meta.dirname, "../..");
  const docker = (args: string[]) =>
    execFileSync("docker", args, { cwd: root, encoding: "utf8", timeout: 30_000 }).trim();
  const compose = (...args: string[]) =>
    docker([
      "compose",
      "--project-directory",
      root,
      "--env-file",
      envFile,
      "-p",
      project,
      "-f",
      "compose.yaml",
      "-f",
      "compose.override.yaml",
      "-f",
      "compose.verify.yaml",
      ...args,
    ]);
  const port = compose("port", "web", "8080");
  if (baseURL !== "http://" + port || !/^127\.0\.0\.1:\d+$/.test(port)) {
    throw new Error("Browser URL does not match the isolated Compose project.");
  }

  const container = compose("ps", "-q", service);
  const marker = docker([
    "inspect",
    "--format",
    '{{index .Config.Labels "com.aiets.verification"}}:{{index .Config.Labels "com.docker.compose.project"}}',
    container,
  ]);
  if (marker !== "true:" + project) {
    throw new Error("Refusing to stop a service outside the verification fixture.");
  }
  return compose;
}

async function retry(page: Page) {
  await page.getByRole("button", { name: "Проверить снова" }).click();
}

async function verifyRecovery(page: Page) {
  const button = page.getByRole("button", { name: "Проверить снова" });
  const result = page.getByRole("status").getByRole("heading");
  // The proxy can recover at different times on distinct connections.
  await expect
    .poll(
      async () => {
        await button.click({ timeout: 7_000 });
        await expect(button).toBeEnabled({ timeout: 7_000 });
        return result.textContent();
      },
      { timeout: 20_000, intervals: [250, 500, 1000] },
    )
    .toBe("Сервис готов к работе");
}

test("real PostgreSQL outage shows 503, preserves liveness and recovers", async ({
  page,
  request,
  baseURL,
}) => {
  const compose = isolatedFixture(baseURL, "db");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Сервис готов к работе" })).toBeVisible();
  try {
    compose("stop", "db");
    const unavailable = page.waitForResponse((response) => response.url().endsWith(readiness));
    await retry(page);
    const response = await unavailable;
    expect(response.status()).toBe(503);
    expect(await response.json()).toEqual({ status: "unavailable" });
    expect((await request.get("/api/v1/health/live")).status()).toBe(200);
    await expect(page.getByRole("heading", { name: "База данных недоступна" })).toBeVisible();
  } finally {
    compose("start", "db");
  }
  await verifyRecovery(page);
});

test("real backend outage shows a request error and recovers", async ({ page, baseURL }) => {
  const compose = isolatedFixture(baseURL, "backend");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Сервис готов к работе" })).toBeVisible();
  try {
    compose("stop", "backend");
    await retry(page);
    await expect(
      page.getByRole("heading", { name: "Не удалось проверить состояние" }),
    ).toBeVisible();
  } finally {
    compose("start", "backend");
  }
  await verifyRecovery(page);
});

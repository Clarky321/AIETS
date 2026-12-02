import type { Page } from "@playwright/test";
import { isolatedFixture } from "./compose";

import { expect, test } from "./fixtures";

const readiness = "/api/v1/health/ready";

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

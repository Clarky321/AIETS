import { expect, test } from "./fixtures";

test("home renders ready status from the real API and can check again", async ({ page }) => {
  const readyResponse = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/health/ready"),
  );
  expect((await page.goto("/"))?.status()).toBe(200);
  expect((await readyResponse).status()).toBe(200);
  await expect(page.getByRole("heading", { name: "Состояние сервиса" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Сервис готов к работе" })).toBeVisible();
  const retryResponse = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/health/ready"),
  );
  await page.getByRole("button", { name: "Проверить снова" }).click();
  expect((await retryResponse).status()).toBe(200);
  await expect(page.getByRole("heading", { name: "Сервис готов к работе" })).toBeVisible();
});

test("SPA deep link renders and unknown API URLs stay JSON 404", async ({ page, request }) => {
  expect((await page.goto("/status/nested"))?.status()).toBe(200);
  await expect(page.getByRole("heading", { name: "Сервис готов к работе" })).toBeVisible();
  const missing = await request.get("/api/v1/no-such-operation");
  expect(missing.status()).toBe(404);
  expect(await missing.json()).toEqual({ detail: "Not found." });
});

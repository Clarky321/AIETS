import { defineConfig, devices } from "@playwright/test";
import { resolve } from "node:path";

const artifactDir = process.env.AIETS_E2E_ARTIFACTS ?? resolve("../artifacts/verification/browser");

export default defineConfig({
  testDir: "./e2e",
  timeout: 65_000,
  expect: { timeout: 10_000 },
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  outputDir: resolve(artifactDir, process.env.AIETS_E2E_GROUP ?? "browser"),
  reporter: [["list"]],
  use: {
    ...devices["Desktop Chrome"],
    baseURL: process.env.AIETS_E2E_BASE_URL ?? "http://127.0.0.1:8080",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "browser", testMatch: "**/status.pw.ts" },
    { name: "outages", testMatch: "**/outages.pw.ts" },
    {
      name: "organizations",
      testMatch: "**/organizations.pw.ts",
      use: { trace: "off", actionTimeout: 12_000 },
    },
  ],
});

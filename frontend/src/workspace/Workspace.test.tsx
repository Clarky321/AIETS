import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { App } from "../App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function access(id: string, name: string) {
  return {
    organization: { id, slug: id, name, timezone: "UTC", is_active: true, archived_at: null },
    role: "viewer",
    permissions: ["organization.read", "people.read"],
  };
}

function result(name: string) {
  return Response.json({
    count: 1,
    next: null,
    previous: null,
    results: [{ id: name, display_name: name, is_active: true }],
  });
}

it("aborts the old organization request and renders only the selected directory", async () => {
  let firstSignal: AbortSignal | undefined;
  let finishFirst!: (response: Response) => void;
  const first = new Promise<Response>((resolve) => {
    finishFirst = resolve;
  });

  vi.stubGlobal(
    "fetch",
    vi.fn((request: Request) => {
      const path = new URL(request.url).pathname;
      switch (path) {
        case "/api/v1/auth/me":
          return Promise.resolve(
            Response.json({ id: "operator", username: "qa", is_platform_admin: false }),
          );
        case "/api/v1/organizations":
          return Promise.resolve(
            Response.json([access("org-a", "Организация A"), access("org-b", "Организация B")]),
          );
        case "/api/v1/organizations/org-a/employees":
          firstSignal = request.signal;
          return first;
        case "/api/v1/organizations/org-b/employees":
          return Promise.resolve(result("Работник B"));
        case "/api/v1/health/ready":
          return Promise.resolve(Response.json({ status: "ready" }));
        default:
          return Promise.reject(new Error("Unexpected request"));
      }
    }),
  );

  render(<App />);
  const selector = await screen.findByLabelText("Организация", { exact: true });
  await screen.findByRole("option", { name: "Организация A" });
  fireEvent.change(selector, { target: { value: "org-a" } });
  await waitFor(() => expect(firstSignal).toBeDefined());
  fireEvent.change(selector, { target: { value: "org-b" } });
  expect(await screen.findByText("Работник B")).toBeTruthy();
  expect(firstSignal?.aborted).toBe(true);
  await act(async () => finishFirst(result("Работник A")));
  expect(screen.queryByText("Работник A")).toBeNull();
  expect(screen.queryByRole("button", { name: "Добавить сотрудника" })).toBeNull();
});

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { CatalogTable } from "./CatalogTable";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

it("uses the current organization and sends debounced search, sorting and mode to the API", async () => {
  const calls: Request[] = [];
  const load = vi.spyOn(globalThis, "fetch").mockImplementation(async (request) => {
    if (!(request instanceof Request)) throw new Error("Expected an HTTP request");
    calls.push(request);
    return Response.json({ count: 0, next: null, previous: null, results: [] });
  });
  const accessLost = vi.fn();
  const open = vi.fn();
  const { unmount } = render(
    <CatalogTable orgId="org-a" resource="item-models" onAccessLost={accessLost} open={open} />,
  );
  await screen.findByText("Записей нет.");
  fireEvent.change(screen.getByLabelText("Поиск", { exact: true }), { target: { value: "M404" } });
  fireEvent.change(screen.getByLabelText("Режим учёта"), { target: { value: "SERIALIZED" } });
  fireEvent.change(screen.getByLabelText("Сортировка"), { target: { value: "-sku" } });
  await waitFor(() => {
    expect(
      calls.some((request) => {
        const url = new URL(request.url);
        return (
          url.pathname === "/api/v1/organizations/org-a/item-models" &&
          url.searchParams.get("search") === "M404" &&
          url.searchParams.get("tracking_mode") === "SERIALIZED" &&
          url.searchParams.get("ordering") === "-sku"
        );
      }),
    ).toBe(true);
  });
  const current = calls.at(-1);
  unmount();
  expect(current?.signal.aborted).toBe(true);
  expect(load).toHaveBeenCalled();
});

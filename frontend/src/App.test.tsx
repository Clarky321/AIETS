import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("service status", () => {
  it("shows loading, then renders the readiness response", async () => {
    const fetch = vi.fn().mockResolvedValue(Response.json({ status: "ready" }));
    vi.stubGlobal("fetch", fetch);
    render(<App />);

    expect(screen.getByText("Проверка подключения")).toBeTruthy();
    expect(await screen.findByText("Сервис готов к работе")).toBeTruthy();
    expect(fetch).toHaveBeenCalledWith(
      expect.objectContaining({ url: expect.stringMatching(/\/api\/v1\/health\/ready$/) }),
    );
  });

  it("shows a real readiness 503 as database unavailable and retries on request", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(Response.json({ status: "unavailable" }, { status: 503 }))
        .mockResolvedValueOnce(Response.json({ status: "ready" })),
    );
    render(<App />);

    expect(await screen.findByText("База данных недоступна")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Проверить снова" }));
    expect(await screen.findByText("Сервис готов к работе")).toBeTruthy();
  });

  it("shows a network error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Network error")));
    render(<App />);
    expect(await screen.findByText("Не удалось проверить состояние")).toBeTruthy();
  });

  it("rejects a 200 response with an unexpected payload", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ status: "unavailable" })));
    render(<App />);
    expect(await screen.findByText("Не удалось проверить состояние")).toBeTruthy();
  });
});

import createClient from "openapi-fetch";

import type { paths } from "./schema";

const client = createClient<paths>({
  baseUrl: window.location.origin,
  fetch: (request) => globalThis.fetch(request),
});

export async function getReadiness(signal: AbortSignal): Promise<"ready" | "unavailable"> {
  const { data, error, response } = await client.GET("/api/v1/health/ready", {
    cache: "no-store",
    signal: AbortSignal.any([signal, AbortSignal.timeout(5_000)]),
    headers: { Accept: "application/json" },
  });

  if (response.status === 200 && data?.status === "ready") {
    return data.status;
  }
  if (response.status === 503 && error?.status === "unavailable") {
    return error.status;
  }
  throw new Error("Unexpected readiness response");
}

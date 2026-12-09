import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

type Service = "db" | "backend";

export function isolatedFixture(baseURL: string | undefined, service: Service) {
  const project = process.env.AIETS_E2E_PROJECT;
  const envFile = process.env.AIETS_E2E_ENV;
  if (!project || !/^aiets-verify-[0-9a-f]{12}$/.test(project) || !envFile) {
    throw new Error("Run this project through scripts/project.py test --group e2e.");
  }

  const root = resolve(import.meta.dirname, "../..");
  const docker = (args: string[]) =>
    execFileSync("docker", args, { cwd: root, encoding: "utf8", timeout: 30_000 }).trim();
  const prefix = [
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
  ];
  const compose = (...args: string[]) => docker([...prefix, ...args]);
  const port = compose("port", "web", "8080");
  if (baseURL !== "http://" + port || !/^127\.0\.0\.1:\d+$/.test(port)) {
    throw new Error("Browser URL does not match the isolated Compose project.");
  }
  const container = compose("ps", "-q", service);
  if (!/^[0-9a-f]{12,64}$/.test(container)) throw new Error("Missing isolated service container.");
  const marker = docker([
    "inspect",
    "--format",
    '{{index .Config.Labels "com.aiets.verification"}}:{{index .Config.Labels "com.docker.compose.project"}}',
    container,
  ]);
  if (marker !== "true:" + project) {
    throw new Error("Refusing to modify a service outside the verification fixture.");
  }
  return compose;
}

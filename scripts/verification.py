"""Run the same verification groups locally and in GitHub Actions."""

import json
import os
import secrets
import shutil
import sys
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path

from project_runtime import (
    ARTIFACTS,
    BACKEND,
    FRONTEND,
    ROOT,
    ProjectError,
    Stack,
    capture,
    git,
    pnpm,
    redact,
    source,
    uv,
)

GITLEAKS = (
    "zricethezav/gitleaks:v8.30.1@sha256:"
    "c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f"
)
TRIVY = (
    "aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"
)
GROUPS = ("backend", "frontend", "quality", "e2e", "all")


class Report:
    def __init__(self, mode):
        now = datetime.now().astimezone()
        self.data = {"date": now.isoformat(), "milestone": "M2", "mode": mode, "checks": []}
        self.directory = ARTIFACTS / (now.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8])
        self.directory.mkdir(parents=True)
        self.secrets = ()

    def add(self, name, status, command, seconds=0, code=None, reason=""):
        self.data["checks"].append(
            {
                "component": name,
                "command": command,
                "status": status,
                "duration_seconds": round(seconds, 3),
                "exit_code": code,
                "reason": reason,
            }
        )
        print(f"[{status}] {name}" + (f": {reason}" if reason else ""), flush=True)
        return status == "PASS"

    def run(self, name, command, *, needs=True, cwd=ROOT, env=None, timeout=180, output_file=None):
        display = redact(" ".join(str(part) for part in command), self.secrets)
        if not needs:
            return self.add(name, "BLOCKED", display, reason="A prerequisite did not pass.")

        started = time.monotonic()
        print(f"\n[{name}] {display}", flush=True)
        try:
            result = capture(command, cwd=cwd, env=env, timeout=timeout)
        except ProjectError as error:
            status = "BLOCKED" if error.code == 2 else "FAIL"
            return self.add(
                name, status, display, time.monotonic() - started, error.code, str(error)
            )

        output = redact(result.stdout, self.secrets)
        if output_file is not None:
            output_file.write_text(output, encoding="utf-8")
        elif output.strip():
            print(output.rstrip(), flush=True)
        status = "PASS" if result.returncode == 0 else "FAIL"
        reason = (
            ""
            if result.returncode == 0
            else (" ".join(output.strip().splitlines()[-4:])[:600] or "See the command exit code.")
        )
        return self.add(
            name, status, display, time.monotonic() - started, result.returncode, reason
        )

    def finish(self):
        checks = self.data["checks"]
        statuses = {check["status"] for check in checks}
        overall = next((status for status in ("FAIL", "BLOCKED") if status in statuses), "PASS")
        self.data["overall"] = overall
        self.data["components"] = list(dict.fromkeys(check["component"] for check in checks))

        def cell(value):
            if value is None:
                return "—"
            return str(value).replace("|", r"\|").replace("\n", " ")

        rows = [
            "# AIETS verification",
            "",
            f"- Result: **{overall}**",
            f"- Date: {self.data['date']}",
            f"- Milestone: {self.data['milestone']}",
            f"- Mode: {self.data['mode']}",
            f"- Git: {self.data.get('branch', 'unknown')} / {self.data.get('sha', 'unknown')}",
            f"- Working tree dirty: {self.data.get('dirty', 'unknown')}",
            "",
            "| Component | Status | Exit code | Seconds | Command | Reason |",
            "|---|---|---:|---:|---|---|",
        ]
        for check in checks:
            values = (
                check["component"],
                check["status"],
                check["exit_code"],
                check["duration_seconds"],
                check["command"],
                check["reason"],
            )
            rows.append("| " + " | ".join(cell(value) for value in values) + " |")
        markdown = "\n".join(rows) + "\n"
        (self.directory / "report.md").write_text(markdown, encoding="utf-8")
        (self.directory / "report.json").write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with Path(summary).open("a", encoding="utf-8") as file:
                file.write(markdown)
        print(f"\nVerification {overall}. Report: {self.directory}", flush=True)
        return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[overall]


def make_fixture(directory):
    project = "aiets-verify-" + uuid.uuid4().hex[:12]
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(("COMPOSE_", "POSTGRES_", "DJANGO_", "AIETS_E2E_"))
        and key.upper() not in {"WEB_PORT", "DEV_DB_PORT"}
    }
    # These credentials belong only to the fixture. The file stays outside report artifacts.
    password, secret_key = secrets.token_hex(24), secrets.token_hex(32)
    path = directory / ".env"
    with path.open("x", encoding="utf-8") as file:
        file.write(
            f"POSTGRES_PASSWORD={password}\nDJANGO_SECRET_KEY={secret_key}\n"
            "POSTGRES_DB=itam\nPOSTGRES_USER=itam\n"
            "DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost\nWEB_PORT=0\n"
        )
    stack = Stack(path, project, fixture=True, env=environment)
    stack.secrets = (password, secret_key)
    stack.label_build()
    return stack, password


def audit_sources(report, directory):
    base = ["docker", "run", "--rm"]
    history = [
        *base,
        "--entrypoint",
        "sh",
        "-v",
        f"{ROOT}:/repo:ro",
        GITLEAKS,
        "-ec",
        "git config --global --add safe.directory /repo && gitleaks git --redact --no-banner /repo",
    ]
    report.run("secret scan / history", history, timeout=120)
    scanned = directory / "source"
    scanned.mkdir()
    files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if files.returncode:
        report.add(
            "secret scan / working tree", "BLOCKED", "git ls-files", reason="Git read failed."
        )
        return
    for name in set(files.stdout.split("\0")) - {""}:
        candidate = ROOT / name
        if candidate.is_file() and not candidate.is_symlink():
            destination = scanned / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(candidate, destination)
    report.run(
        "secret scan / working tree",
        [*base, "-v", f"{scanned}:/scan:ro", GITLEAKS, "dir", "--redact", "--no-banner", "/scan"],
        timeout=120,
    )


def quality_checks(report, python_ok, node_ok, node):
    report.run("CLI tests", [sys.executable, "-m", "unittest", "discover", "-s", "scripts"])
    for name, args in (
        ("ruff lint", ["ruff", "check"]),
        ("ruff format", ["ruff", "format", "--check"]),
    ):
        report.run(
            name,
            [*uv(), "run", "--frozen", *args, "--config", "pyproject.toml", ".", "../scripts"],
            cwd=BACKEND,
            needs=python_ok,
        )
    report.run("mypy", [*uv(), "run", "--frozen", "mypy"], cwd=BACKEND, needs=python_ok)
    for check in ("lint", "format:check", "typecheck"):
        report.run(f"frontend {check}", [*node, check], cwd=FRONTEND, needs=node_ok)


def backend_checks(report, stack, password, ready, python_ok):
    db_env = dict(
        stack.env,
        POSTGRES_DB="itam",
        POSTGRES_USER="itam",
        POSTGRES_PASSWORD=password,
        POSTGRES_HOST="127.0.0.1",
        DJANGO_SETTINGS_MODULE="config.settings.test",
    )
    if ready:
        try:
            db_env["POSTGRES_PORT"] = str(stack.port("db", 5432))
        except ProjectError as error:
            report.add(
                "PostgreSQL port",
                "FAIL",
                "docker compose port db 5432",
                code=error.code,
                reason=str(error),
            )
            ready = False

    manage = [*uv(), "run", "--frozen", "python", "manage.py"]
    report.run("Django system checks", [*manage, "check"], cwd=BACKEND, needs=python_ok)
    for name, arguments in (
        ("migration drift", ["makemigrations", "--check", "--dry-run"]),
        ("migrations applied", ["migrate", "--check"]),
        ("idempotent migrate", ["migrate", "--noinput"]),
        ("backend tests", []),
    ):
        command = [*manage, *arguments] if arguments else [*uv(), "run", "--frozen", "pytest"]
        report.run(name, command, cwd=BACKEND, env=db_env, needs=python_ok and ready)


def compose_checks(report, stack, node_ok, node, *, ci, full, e2e):
    base_config = [
        *stack.command[: stack.command.index("-f")],
        "-f",
        ROOT / "compose.yaml",
        "config",
        "--quiet",
    ]
    base_ok = report.run("production-shaped config", base_config, env=stack.env)
    config_ok = report.run("verification config", stack.argv("config", "--quiet"), env=stack.env)
    ready = report.run(
        "Compose build, migrate and start",
        stack.argv("up", "--build", "--wait", "--wait-timeout", "120"),
        needs=base_ok and config_ok,
        env=stack.env,
        timeout=650,
    )
    try:
        url = stack.url() if ready else ""
    except ProjectError as error:
        report.add(
            "Compose web port",
            "FAIL",
            "docker compose port web 8080",
            code=error.code,
            reason=str(error),
        )
        url, ready = "", False

    if full:
        report.run("HTTP smoke", [sys.executable, "scripts/smoke.py", "--url", url], needs=ready)
        report.run(
            "Django deployment settings",
            stack.argv(
                "exec",
                "-T",
                "-e",
                "DJANGO_HTTPS=1",
                "-e",
                "DJANGO_HSTS_INCLUDE_SUBDOMAINS=1",
                "-e",
                "DJANGO_HSTS_PRELOAD=1",
                "backend",
                "python",
                "manage.py",
                "check",
                "--deploy",
                "--fail-level",
                "WARNING",
            ),
            env=stack.env,
            needs=ready,
        )

    if e2e:
        chromium = [*node, "exec", "playwright", "install"]
        if ci and sys.platform == "linux":
            chromium.append("--with-deps")
        browser = report.run(
            "Chromium install", [*chromium, "chromium"], cwd=FRONTEND, needs=node_ok, timeout=600
        )
        e2e_env = dict(
            stack.env,
            AIETS_E2E_BASE_URL=url,
            AIETS_E2E_PROJECT=stack.project,
            AIETS_E2E_ENV=str(stack.env_file),
            AIETS_E2E_ARTIFACTS=str(report.directory / "e2e"),
        )
        # Verify ordinary workflows before deliberately interrupting the shared test stack.
        for group in ("browser", "organizations", "outages"):
            report.run(
                f"E2E {group}",
                [*node, "exec", "playwright", "test", "--project", group],
                cwd=FRONTEND,
                env=dict(e2e_env, AIETS_E2E_GROUP=group),
                needs=ready and browser,
                timeout=230,
            )

    if ready and full:
        for image in ("backend", "web"):
            report.run(
                f"image scan / {image}",
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    "/var/run/docker.sock:/var/run/docker.sock",
                    "-v",
                    "aiets-trivy-cache:/root/.cache/",
                    TRIVY,
                    "image",
                    "--scanners",
                    "vuln",
                    "--severity",
                    "HIGH,CRITICAL",
                    "--ignore-unfixed",
                    "--exit-code",
                    "1",
                    f"{stack.project}-{image}:local",
                ],
                timeout=300,
            )
    elif full:
        report.add("image scan", "BLOCKED", "trivy image", reason="Compose build did not pass.")
    return ready


def run_suite(report, group, *, full=False, ci=False):
    backend = group in {"backend", "all"}
    frontend = group in {"frontend", "all"}
    quality = group in {"quality", "all"}
    e2e = group in {"e2e", "all"}
    node = pnpm() if frontend or quality or e2e else []
    python_ok = (backend or quality) and report.run(
        "locked Python install", [*uv(), "sync", "--locked"], cwd=BACKEND, timeout=300
    )
    node_ok = bool(node) and report.run(
        "frozen pnpm install", [*node, "install", "--frozen-lockfile"], cwd=FRONTEND, timeout=300
    )
    if quality:
        quality_checks(report, python_ok, node_ok, node)
    if frontend:
        report.run("frontend tests", [*node, "test"], cwd=FRONTEND, needs=node_ok)
    if full:
        report.run(
            "OpenAPI and typed client drift",
            [*uv(), "run", "--project", "backend", "--frozen", "python", "scripts/contract.py"],
            needs=python_ok and node_ok,
        )
    if backend or e2e:
        with tempfile.TemporaryDirectory(prefix="aiets-fixture-") as temp:
            directory = Path(temp)
            stack, password = make_fixture(directory)
            report.secrets = stack.secrets
            try:
                if full or e2e:
                    ready = compose_checks(report, stack, node_ok, node, ci=ci, full=full, e2e=e2e)
                else:
                    ready = report.run(
                        "isolated PostgreSQL",
                        stack.argv("up", "--wait", "--wait-timeout", "90", "db"),
                        env=stack.env,
                        timeout=120,
                    )
                    if ready:
                        manage = [
                            *uv(),
                            "run",
                            "--frozen",
                            "python",
                            "manage.py",
                            "migrate",
                            "--noinput",
                        ]
                        ready = report.run(
                            "initial migrations",
                            manage,
                            cwd=BACKEND,
                            env=dict(
                                stack.env,
                                POSTGRES_PASSWORD=password,
                                POSTGRES_PORT=str(stack.port("db", 5432)),
                                DJANGO_SETTINGS_MODULE="config.settings.test",
                            ),
                            needs=python_ok,
                        )
                if backend:
                    backend_checks(report, stack, password, ready, python_ok)

                if full:
                    audit_sources(report, directory)
                    export = directory / "requirements.txt"
                    exported = report.run(
                        "export locked Python requirements",
                        [
                            *uv(),
                            "export",
                            "--locked",
                            "--format",
                            "requirements-txt",
                            "--all-groups",
                            "--output-file",
                            export,
                            "--quiet",
                        ],
                        cwd=BACKEND,
                        needs=python_ok,
                    )
                    report.run(
                        "Python dependency audit",
                        [*uv(), "run", "--frozen", "pip-audit", "--require-hashes", "-r", export],
                        cwd=BACKEND,
                        needs=exported,
                        timeout=240,
                    )
                    report.run(
                        "frontend dependency audit",
                        [*node, "audit", "--audit-level", "high"],
                        cwd=FRONTEND,
                        needs=node_ok,
                        timeout=180,
                    )
            finally:
                if any(c["status"] in {"FAIL", "BLOCKED"} for c in report.data["checks"]):
                    report.run(
                        "Compose diagnostic logs",
                        stack.argv(
                            "logs", "--no-color", "--tail", "100", "migrate", "backend", "web"
                        ),
                        env=stack.env,
                        timeout=30,
                        output_file=report.directory / "compose.log",
                    )
                report.run(
                    "remove isolated fixture",
                    stack.argv("down", "--volumes"),
                    env=stack.env,
                    timeout=60,
                )


def verify(mode, group, quick):
    report = Report(mode)
    try:
        report.data.update(source())
        if mode == "quick":
            quick(report)
        else:
            run_suite(report, group, full=mode in {"full", "ci"}, ci=mode == "ci")
    except ProjectError as error:
        report.add(
            "verification runner", "BLOCKED", "toolchain", code=error.code, reason=str(error)
        )
    except (OSError, ValueError, RuntimeError) as error:
        report.add(
            "verification runner",
            "FAIL",
            "toolchain",
            code=1,
            reason=redact(str(error), report.secrets),
        )
    except KeyboardInterrupt:
        report.add("verification runner", "BLOCKED", "verify", code=130, reason="Interrupted.")
        report.finish()
        return 130
    return report.finish()

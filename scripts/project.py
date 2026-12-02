"""Manage and verify the AIETS development stack."""

import argparse
import os
import re
import socket
import sys
from pathlib import Path

from project_runtime import (
    FRONTEND,
    ROOT,
    ProjectError,
    Stack,
    capture,
    pnpm,
    pnpm_pin,
    required_files,
    source,
    uv,
)
from smoke import base_url, check_health, check_http, wait_ready
from verification import GROUPS, verify


def version(command, name, accepts, *, cwd=ROOT, timeout=30):
    result = capture(command, cwd=cwd, timeout=timeout)
    value = result.stdout.strip()
    if result.returncode or not accepts(value):
        raise ProjectError(f"{name} is unavailable or has an unsupported version.", 2)
    print(f"{name}: {value}", flush=True)


def check_toolchain(profile):
    print(f"Python: {sys.version.split()[0]}", flush=True)
    if profile in {"native", "all"}:
        if sys.version_info[:2] != (3, 13):
            raise ProjectError("Use Python 3.13 for native development.", 2)
        version([*uv(), "--version"], "uv", lambda s: s.startswith("uv 0.13.12 "))
        version(["node", "--version"], "Node.js", lambda s: s.startswith("v24."))
        version(
            [*pnpm(), "--version"],
            "pnpm",
            lambda s: s.splitlines()[-1] == pnpm_pin(),
            cwd=FRONTEND,
            timeout=120,
        )
    if profile in {"docker", "all"}:
        version(
            ["docker", "compose", "version", "--short"],
            "Docker Compose",
            lambda s: bool(re.match(r"^v?(?:[2-9]|\d{2,})\.", s)),
        )
        version(
            ["docker", "info", "--format", "{{.OSType}}"],
            "Docker Engine",
            lambda s: s == "linux",
            timeout=15,
        )


def check_ports(stack, config, profile):
    configured_ports = {}
    if profile in {"all", "docker"}:
        for service_name, service in config["services"].items():
            for port in service.get("ports", []):
                published = int(port.get("published") or 0)
                if published:
                    configured_ports[published] = (service_name, int(port["target"]))
    if profile in {"all", "native"}:
        configured_ports.update({8000: None, 5173: None})
        if "POSTGRES_PORT" in os.environ:
            try:
                native_db_port = int(os.environ["POSTGRES_PORT"])
                print(f"Native PostgreSQL port: {native_db_port} (set by POSTGRES_PORT).")
            except ValueError as error:
                raise ProjectError("POSTGRES_PORT must be numeric.", 2) from error
        else:
            print("Native PostgreSQL uses port 5432 by default; an active DB may own it.")

    conflicts = []
    for port, service in sorted(configured_ports.items()):
        with socket.socket() as listener:
            try:
                if os.name == "nt":
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                listener.bind(("127.0.0.1", port))
            except OSError:
                if service:
                    try:
                        if stack.port(*service) == port:
                            print(f"Port {port}: used by this Compose project.")
                            continue
                    except ProjectError:
                        pass
                conflicts.append(port)
            else:
                print(f"Port {port}: available.")
    if conflicts:
        raise ProjectError(f"Ports already in use: {', '.join(map(str, conflicts))}.", 2)


def doctor(stack, profile, *, ports=True):
    missing = [str(file.relative_to(ROOT)) for file in required_files() if not file.is_file()]
    if missing:
        raise ProjectError("Missing files: " + ", ".join(missing), 2)
    version(["git", "--version"], "Git", lambda s: s.startswith("git version "))
    check_toolchain(profile)
    config = stack.config() if profile in {"all", "docker"} else {}
    if ports:
        check_ports(stack, config, profile)
    print(f"Environment check passed ({profile}).")


def start(stack, rebuild):
    stack.label_build()
    args = ["up", "--wait", "--wait-timeout", "120"]
    if rebuild:
        args.insert(1, "--build")
    stack.run(*args, timeout=650)
    url = stack.url()
    wait_ready(url)
    print(f"AIETS is ready at {url}")


def status(stack):
    revision = source()
    print(f"Source: {revision['branch']} {revision['sha']} (dirty={revision['dirty']})")
    stack.run("ps", "--all", timeout=30)
    for service in ("backend", "web"):
        container = stack.read("ps", "-q", service).strip()
        if not container:
            print(f"{service}: no running container.")
            continue
        template = (
            '{{.Image}} revision={{index .Config.Labels "org.opencontainers.image.revision"}}'
            ' dirty={{index .Config.Labels "com.aiets.source.dirty"}}'
        )
        result = capture(["docker", "inspect", "--format", template, container], env=stack.env)
        if result.returncode:
            raise ProjectError(f"Could not inspect the {service} image.", result.returncode)
        print(f"{service}: {result.stdout.strip()}")
    url = stack.url()
    print(f"Application: {url}")
    check_health(url)


def add_stack_args(parser):
    parser.add_argument(
        "--env-file",
        type=Path,
        default=ROOT / ".env",
        help="Compose env file (default: repository .env).",
    )
    parser.add_argument("--project", help="Compose project name (default: repository project).")


def add_url(parser):
    parser.add_argument("--url", type=base_url, help="Base URL of the running application.")


def parser_for_project():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    descriptions = {
        "doctor": "Inspect the environment and development ports.",
        "start": "Start Compose and wait for application readiness.",
        "stop": "Stop Compose while preserving volumes.",
        "restart": "Restart Compose while preserving volumes.",
        "status": "Show Git, runtime revisions, services and health.",
        "logs": "Print redacted Compose logs.",
        "smoke": "Check the running application with read-only HTTP requests.",
        "test": "Run a selected test group.",
        "verify": "Run verification and write JSON and Markdown reports.",
        "contract": "Check or regenerate the OpenAPI contract and client types.",
    }
    for name, description in descriptions.items():
        command = commands.add_parser(name, help=description, description=description)
        if name in {"doctor", "start", "stop", "restart", "status", "logs", "smoke", "verify"}:
            add_stack_args(command)
        if name == "doctor":
            command.add_argument("--profile", choices=["native", "docker", "all"], default="docker")
        if name in {"start", "restart"}:
            command.add_argument("--build", action="store_true", help="Rebuild the images.")
        if name in {"smoke", "verify"}:
            add_url(command)
        if name == "logs":
            command.add_argument("--tail", type=int, default=100, metavar="1..10000")
            command.add_argument("--follow", action="store_true")
            command.add_argument(
                "services", nargs="*", metavar="SERVICE", help="Filter by Compose service."
            )
        if name == "test":
            command.add_argument("--group", choices=GROUPS, default="all")
        if name == "verify":
            modes = command.add_mutually_exclusive_group()
            for mode in ("quick", "full", "ci"):
                modes.add_argument(f"--{mode}", dest="mode", action="store_const", const=mode)
            command.set_defaults(mode="quick")
        if name == "contract":
            command.add_argument("--write", action="store_true")
    return parser


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = parser_for_project()
    args = parser.parse_args()
    command = args.command
    stack = Stack(args.env_file, args.project) if hasattr(args, "env_file") else None

    try:
        if command == "verify":
            if args.mode != "quick" and (
                args.url or args.project or args.env_file != ROOT / ".env"
            ):
                parser.error("--url, --project and --env-file apply only to --quick.")

            def quick(report):
                doctor_args = (
                    [
                        sys.executable,
                        "-c",
                        "import sys; assert sys.version_info >= (3, 11); print(sys.version)",
                    ]
                    if args.url
                    else [
                        sys.executable,
                        "scripts/project.py",
                        "doctor",
                        "--profile",
                        "docker",
                        "--env-file",
                        stack.env_file,
                    ]
                )
                if not args.url and args.project:
                    doctor_args += ["--project", args.project]
                report.run("environment", doctor_args, timeout=75)
                smoke_args = [sys.executable, "scripts/project.py", "smoke"]
                if args.url:
                    smoke_args += ["--url", args.url]
                else:
                    smoke_args += ["--env-file", stack.env_file]
                    if args.project:
                        smoke_args += ["--project", args.project]
                report.run("application health and HTTP smoke", smoke_args, timeout=75)
                report.add("full checks", "SKIP", "verify --full", reason="Quick mode selected.")

            return verify(args.mode, "all", quick)
        if command == "test":
            return verify(f"test:{args.group}", args.group, None)
        if command == "contract":
            arguments = [sys.executable, "scripts/contract.py"]
            if args.write:
                arguments.append("--write")
            from project_runtime import call

            call([*uv(), "run", "--project", "backend", "--frozen", *arguments[1:]], timeout=90)
            return 0
        if command == "doctor":
            doctor(stack, args.profile)
            return 0
        if command == "smoke" and args.url:
            check_http(args.url)
            return 0

        config = stack.config()
        if command == "smoke":
            check_http(stack.url())
        elif command == "status":
            status(stack)
        elif command == "stop":
            stack.run("down", timeout=90)
        elif command in {"start", "restart"}:
            if command == "restart":
                stack.run("down", timeout=90)
            start(stack, args.build)
        elif command == "logs":
            if not 1 <= args.tail <= 10000:
                parser.error("--tail must be between 1 and 10000.")
            if missing := set(args.services) - config["services"].keys():
                parser.error(f"Unknown Compose service: {', '.join(sorted(missing))}.")
            return stack.logs(args.services, args.tail, follow=args.follow)
    except ProjectError as error:
        print(f"Error: {error}", file=sys.stderr)
        return error.code
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())

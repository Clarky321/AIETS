"""Shared process, toolchain and Compose operations."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
ARTIFACTS = ROOT / "artifacts" / "verification"
SENSITIVE_KEY = re.compile(r"password|secret|token|credential|api.?key", re.IGNORECASE)
SENSITIVE_TEXT = re.compile(
    r"(?i)(\b(?:password|secret(?:_key)?|token|credential|api[_-]?key)\b\s*[:=]\s*"
    r"|\bbearer\s+)([^\s&,;]+)"
)


class ProjectError(Exception):
    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def redact(output, secrets=()):
    for secret in sorted(set(secrets), key=len, reverse=True):
        if secret:
            output = output.replace(secret, "[redacted]")
    return SENSITIVE_TEXT.sub(r"\1[redacted]", output)


def execute(command, *, cwd=ROOT, env=None, timeout=120):
    return subprocess.run(
        [str(arg) for arg in command],
        cwd=cwd,
        env=env,
        timeout=timeout,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def capture(command, **kwargs):
    try:
        return execute(command, **kwargs)
    except FileNotFoundError as error:
        raise ProjectError(f"Required tool is missing: {command[0]}", 2) from error
    except subprocess.TimeoutExpired as error:
        raise ProjectError(f"Command exceeded its timeout: {command[0]}", 124) from error
    except OSError as error:
        raise ProjectError(f"Could not run {command[0]}: {error.strerror}", 2) from error


def call(command, *, secrets=(), **kwargs):
    result = capture(command, **kwargs)
    output = redact(result.stdout, secrets).strip()
    if output:
        print(output, flush=True)
    if result.returncode:
        raise ProjectError(f"{command[0]} exited with code {result.returncode}.", result.returncode)
    return output


def git(*args):
    return capture(["git", *args], timeout=15)


def source():
    def read(*args):
        result = git(*args)
        if result.returncode:
            raise ProjectError("Could not read the Git revision.")
        return result.stdout.strip()

    return {
        "branch": os.getenv("GITHUB_HEAD_REF")
        or os.getenv("GITHUB_REF_NAME")
        or read("rev-parse", "--abbrev-ref", "HEAD"),
        "sha": read("rev-parse", "HEAD"),
        "dirty": bool(read("status", "--porcelain")),
    }


def uv():
    if binary := shutil.which("uv"):
        return [binary]
    return [sys.executable, "-m", "uv"]


def pnpm():
    if os.name != "nt" and (binary := shutil.which("pnpm")):
        return [binary]
    if binary := shutil.which("corepack"):
        if os.name == "nt" and binary.lower().endswith(".cmd"):
            corepack_script = Path(binary).parent / "node_modules/corepack/dist/corepack.js"
            if corepack_script.is_file():
                return ["node", str(corepack_script), "pnpm"]
        return [binary, "pnpm"]
    if binary := shutil.which("pnpm"):
        return [binary]
    return ["pnpm"]


def port_from_output(output):
    match = re.fullmatch(r"127\.0\.0\.1:(\d+)", output.strip())
    if not match or not 1 <= int(match[1]) <= 65535:
        raise ProjectError("Compose did not report a published loopback port.")
    return int(match[1])


class Stack:
    def __init__(self, env_file, project=None, *, fixture=False, env=None):
        self.env_file = Path(env_file).resolve()
        self.project = project
        self.env = dict(os.environ if env is None else env)
        self.command = ["docker", "compose", "--project-directory", ROOT]
        self.command += ["--env-file", self.env_file]
        if project:
            self.command += ["-p", project]
        self.command += ["-f", ROOT / "compose.yaml", "-f", ROOT / "compose.override.yaml"]
        if fixture:
            self.command += ["-f", ROOT / "compose.verify.yaml"]
        self.secrets = ()

    def argv(self, *args):
        return [*self.command, *args]

    def read(self, *args, timeout=30):
        result = capture(self.argv(*args), env=self.env, timeout=timeout)
        if result.returncode:
            raise ProjectError(
                f"Compose {args[0]} failed. Check Docker and the env file.", result.returncode
            )
        return result.stdout

    def run(self, *args, timeout=120):
        return call(self.argv(*args), env=self.env, timeout=timeout, secrets=self.secrets)

    def config(self):
        if not self.env_file.is_file():
            raise ProjectError("Create an env file from .env.example and fill the empty values.", 2)
        try:
            config = json.loads(self.read("config", "--format", "json"))
        except json.JSONDecodeError as error:
            raise ProjectError("Compose returned invalid configuration JSON.") from error
        self.secrets = tuple(
            str(value)
            for service in config["services"].values()
            for key, value in service.get("environment", {}).items()
            if SENSITIVE_KEY.search(key) and value
        )
        backend = config["services"]["backend"]["environment"]
        key = backend.get("DJANGO_SECRET_KEY", "")
        if len(key) < 50 or key.startswith("django-insecure-"):
            raise ProjectError("DJANGO_SECRET_KEY must contain at least 50 characters.", 2)
        hosts = backend.get("DJANGO_ALLOWED_HOSTS", "").split(",")
        if not any(host.strip() for host in hosts) or any(
            host.strip() == "*" or host.strip().startswith(".") for host in hosts
        ):
            raise ProjectError("Set explicit host names in DJANGO_ALLOWED_HOSTS.", 2)
        return config

    def port(self, service="web", internal=8080):
        return port_from_output(self.read("port", service, str(internal)))

    def url(self):
        return f"http://127.0.0.1:{self.port()}"

    def label_build(self):
        revision = source()
        self.env.update(
            AIETS_SOURCE_REVISION=revision["sha"],
            AIETS_SOURCE_DIRTY=str(revision["dirty"]).lower(),
        )

    def logs(self, services, tail, *, follow=False):
        args = ["logs", "--no-color", "--tail", str(tail)]
        if not follow:
            self.run(*args, *services, timeout=45)
            return 0
        with subprocess.Popen(
            self.argv(*args, "--follow", *services),
            cwd=ROOT,
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        ) as process:
            try:
                for line in process.stdout:
                    print(redact(line, self.secrets), end="", flush=True)
            finally:
                if process.poll() is None:
                    process.terminate()
            return process.wait(timeout=10)


def required_files():
    return (
        ROOT / "compose.yaml",
        ROOT / "compose.override.yaml",
        ROOT / ".env.example",
        BACKEND / "uv.lock",
        FRONTEND / "pnpm-lock.yaml",
        ROOT / "openapi.yaml",
    )


def pnpm_pin():
    package = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    return package["packageManager"].split("@")[1]

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate or verify the OpenAPI contract.")
    parser.add_argument("--write", action="store_true", help="Update the stored contract.")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as directory:
        schema = Path(directory) / "openapi.yaml"
        types = Path(directory) / "schema.d.ts"
        subprocess.run(
            [
                sys.executable,
                "manage.py",
                "spectacular",
                "--settings=config.settings.test",
                "--validate",
                "--fail-on-warn",
                "--file",
                str(schema),
            ],
            cwd=BACKEND,
            check=True,
        )
        subprocess.run(
            ["node", "node_modules/openapi-typescript/bin/cli.js", str(schema), "-o", str(types)],
            cwd=FRONTEND,
            check=True,
        )

        has_drift = False
        for generated, stored in (
            (schema, ROOT / "openapi.yaml"),
            (types, FRONTEND / "src/api/schema.d.ts"),
        ):
            content = generated.read_text(encoding="utf-8")
            if args.write:
                stored.write_text(content, encoding="utf-8", newline="\n")
            elif not stored.is_file() or stored.read_text(encoding="utf-8") != content:
                print(f"Contract drift: {stored.relative_to(ROOT)}", file=sys.stderr)
                has_drift = True
        return int(has_drift)


if __name__ == "__main__":
    sys.exit(main())

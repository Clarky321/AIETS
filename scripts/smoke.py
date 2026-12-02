"""Read-only HTTP contract and SPA verification."""

import argparse
import json
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen


def base_url(value):
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.query
        or parsed.fragment
    ):
        raise argparse.ArgumentTypeError(
            "Use an http(s) URL without credentials, query or fragment."
        )
    return value.rstrip("/")


def fetch(url, timeout=5):
    try:
        response = urlopen(url, timeout=timeout)
    except HTTPError as error:
        response = error
    with response:
        return response.code, response.headers.get_content_type(), response.read()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def expect_json(url, expected_code, body, timeout=5):
    code, content_type, payload = fetch(url, timeout)
    require(
        (code, content_type) == (expected_code, "application/json"),
        f"{urlsplit(url).path}: expected JSON {expected_code}, received {code} {content_type}.",
    )
    require(json.loads(payload) == body, f"{urlsplit(url).path}: unexpected JSON payload.")
    print(f"{code} {urlsplit(url).path}")


def check_health(base, timeout=5):
    errors = []
    for path, state in (("live", "live"), ("ready", "ready")):
        try:
            expect_json(f"{base}/api/v1/health/{path}", 200, {"status": state}, timeout)
        except (OSError, ValueError, RuntimeError) as error:
            errors.append(f"{path}: {error}")
    require(not errors, "\n".join(errors))


def wait_ready(base, timeout=40):
    deadline = time.monotonic() + timeout
    while True:
        try:
            expect_json(f"{base}/api/v1/health/ready", 200, {"status": "ready"}, 2)
        except (OSError, ValueError, RuntimeError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.5)
        else:
            return


def check_http(base, timeout=5):
    check_health(base, timeout)
    for path in ("/api", "/api/", "/api/v1/does-not-exist"):
        expect_json(f"{base}{path}", 404, {"detail": "Not found."}, timeout)

    index = fetch(base + "/", timeout)
    require(
        index[:2] == (200, "text/html") and b'<html lang="ru">' in index[2],
        "Home did not return the application HTML.",
    )
    require(fetch(base + "/status/nested", timeout) == index, "SPA deep link failed.")

    assets = re.findall(rb'(?:src|href)="(/assets/[^"]+)"', index[2])
    require(
        sorted(asset.rsplit(b".", 1)[-1] for asset in assets) == [b"css", b"js"],
        "Expected the compiled SPA JS and CSS.",
    )
    for asset in assets:
        code, content_type, _ = fetch(base + asset.decode(), timeout)
        require(
            code == 200
            and content_type
            in {
                "application/javascript",
                "text/javascript",
                "text/css",
            },
            f"Compiled asset returned {code} {content_type}.",
        )
    require(fetch(base + "/assets/missing.js", timeout)[0] == 404, "Missing asset was not 404.")
    print("200 SPA entry point, deep link and assets. 404 for a missing asset.")

    code, content_type, schema = fetch(base + "/api/v1/schema", timeout)
    require(
        (code, content_type) == (200, "application/vnd.oai.openapi+json"),
        f"OpenAPI endpoint returned {code} {content_type}.",
    )
    require(
        {"/api/v1/health/live", "/api/v1/health/ready"} <= set(json.loads(schema)["paths"]),
        "OpenAPI is missing health operations.",
    )
    print("200 OpenAPI schema")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", type=base_url, default="http://127.0.0.1:8080")
    parser.add_argument("--timeout", type=int, choices=range(1, 31), default=5, metavar="1..30")
    args = parser.parse_args()
    try:
        check_http(args.url, args.timeout)
    except (URLError, OSError, ValueError, RuntimeError) as error:
        print(f"Smoke failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

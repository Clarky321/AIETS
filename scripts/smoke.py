import argparse
import json
import re
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def fetch(url: str) -> tuple[int, str, bytes]:
    try:
        response = urlopen(url, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.code, response.headers.get_content_type(), response.read()


def expect_json(url: str, expected_code: int, expected_body: dict[str, str]) -> None:
    code, content_type, body = fetch(url)
    assert (code, content_type) == (expected_code, "application/json"), (url, code, content_type)
    assert json.loads(body) == expected_body, url
    print(f"{code} {url}")


def wait_ready(base: str) -> None:
    deadline = time.monotonic() + 40
    while True:
        try:
            expect_json(f"{base}/api/v1/health/ready", 200, {"status": "ready"})
        except (URLError, OSError, AssertionError, ValueError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)
        else:
            return


def check_http(base: str) -> None:
    expect_json(f"{base}/api/v1/health/live", 200, {"status": "live"})
    for path in ("/api", "/api/", "/api/v1/does-not-exist"):
        expect_json(f"{base}{path}", 404, {"detail": "Not found."})

    index = fetch(f"{base}/")
    assert index[:2] == (200, "text/html")
    assert b'<html lang="ru">' in index[2]
    assert fetch(f"{base}/status/nested") == index
    print("200 SPA entry point and deep link")

    assets = re.findall(rb'(?:src|href)="(/assets/[^"]+)"', index[2])
    assert sorted(asset.rsplit(b".", 1)[-1] for asset in assets) == [b"css", b"js"]
    for asset in assets:
        code, content_type, _ = fetch(base + asset.decode())
        assert code == 200 and content_type in {
            "application/javascript",
            "text/javascript",
            "text/css",
        }
    assert fetch(f"{base}/assets/missing.js")[0] == 404
    print("200 compiled JS/CSS and 404 for a missing asset")

    code, content_type, schema = fetch(f"{base}/api/v1/schema")
    assert (code, content_type) == (200, "application/vnd.oai.openapi+json")
    assert set(json.loads(schema)["paths"]) == {"/api/v1/health/live", "/api/v1/health/ready"}
    print("200 OpenAPI schema")


def main() -> None:
    parser = argparse.ArgumentParser(description="Exercise a dedicated Compose smoke stack.")
    parser.add_argument("--url", required=True, help="Base URL of the isolated smoke stack.")
    parser.add_argument("--project", required=True, choices=["itam-m0-smoke", "itam-m0-prod-smoke"])
    parser.add_argument("--env-file", required=True)
    args = parser.parse_args()
    base = args.url.rstrip("/")
    compose = ["docker", "compose", "--env-file", args.env_file, "-p", args.project]
    if args.project == "itam-m0-prod-smoke":
        compose += ["-f", "compose.yaml"]

    wait_ready(base)
    check_http(base)
    subprocess.run([*compose, "stop", "db"], check=True, timeout=30)
    try:
        expect_json(f"{base}/api/v1/health/ready", 503, {"status": "unavailable"})
        expect_json(f"{base}/api/v1/health/live", 200, {"status": "live"})
    finally:
        subprocess.run([*compose, "start", "db"], check=True, timeout=30)
    wait_ready(base)


if __name__ == "__main__":
    main()

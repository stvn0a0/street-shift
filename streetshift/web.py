"""Small polite helpers for the public photo catalog. No personal details are sent."""

import json
import time
import urllib.request

CATALOG = "https://planetarycomputer.microsoft.com/api"


def get_json(url: str, body: dict | None = None, tries: int = 4) -> dict:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                return json.load(reply)
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(2 ** (attempt + 1))


def search(collection: str, bbox: list[float]) -> list[dict]:
    body = {"collections": [collection], "bbox": bbox, "limit": 100}
    return get_json(f"{CATALOG}/stac/v1/search", body)["features"]


def signed(collection: str, href: str) -> str:
    token = get_json(f"{CATALOG}/sas/v1/token/{collection}")["token"]
    return f"/vsicurl/{href}?{token}"

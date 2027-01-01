"""Small polite helpers for the public photo catalog. No personal details are sent."""

import json
import time
import urllib.request
from http.client import HTTPException
from urllib.error import HTTPError

CATALOG = "https://planetarycomputer.microsoft.com/api"


def get_json(url: str, body: dict | None = None, tries: int = 4) -> dict:
    """Asks again when the connection fails, the reply breaks off or the server is busy, but not when it refuses the request."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                return json.load(reply)
        except (OSError, HTTPException, ValueError) as problem:  # ValueError: a reply that isn't whole JSON
            refused = isinstance(problem, HTTPError) and problem.code < 500 and problem.code not in (408, 429)
            if refused or attempt == tries - 1:
                raise
            time.sleep(2 ** (attempt + 1))


def search(collection: str, bbox: list[float]) -> list[dict]:
    """Everything the catalog has there. It answers in pages, and each one says how to ask for the next."""
    url, body, found = f"{CATALOG}/stac/v1/search", {"collections": [collection], "bbox": bbox, "limit": 100}, []
    while True:
        page = get_json(url, body)
        found += page["features"]
        following = next((link for link in page.get("links", []) if link["rel"] == "next"), None)
        if following is None:
            return found
        url, more = following["href"], following.get("body", {})
        if following.get("method", "GET").upper() == "GET":
            body = None
        else:
            body = {**(body or {}), **more} if following.get("merge") else more


def signed(collection: str, href: str) -> str:
    token = get_json(f"{CATALOG}/sas/v1/token/{collection}")["token"]
    return f"/vsicurl/{href}?{token}"

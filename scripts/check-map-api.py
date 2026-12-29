"""Smoke-check production health and market API contracts without credentials."""

import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_BASE = os.environ.get("FRESHSCAN_API_BASE", "https://karansingh12-freshscan-api.hf.space").rstrip("/")


def fetch_json(path: str) -> dict:
    request = Request(f"{API_BASE}{path}", headers={"User-Agent": "FreshScanAI-map-monitor/1.0"})
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urlopen(request, timeout=40) as response:
                payload = json.load(response)
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            return payload
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(10)
    raise RuntimeError(f"{path} failed after three attempts: {last_error}")


def check_markets(payload: dict, expected_source: str | None = None) -> int:
    if payload.get("success") is not True or not isinstance(payload.get("markets"), list):
        raise ValueError("Market endpoint returned an invalid response")
    if expected_source and payload.get("source") != expected_source:
        raise ValueError(f"Expected source {expected_source}, got {payload.get('source')}")
    for market in payload["markets"]:
        if not isinstance(market.get("name"), str) or not market["name"]:
            raise ValueError("Market is missing a name")
        if not isinstance(market.get("lat"), (int, float)) or not isinstance(
            market.get("lng"), (int, float)
        ):
            raise ValueError("Market is missing coordinates")
        if market.get("source") in ("openstreetmap", "sample") and market.get("score") is not None:
            raise ValueError("Unverified map location was given a trust score")
    return len(payload["markets"])


def main() -> None:
    health = fetch_json("/api/v1/health")
    if health.get("status") != "ok":
        raise ValueError("Backend health check failed")

    nearby = fetch_json("/api/v1/maps/markets/live?lat=22.5726&lng=88.3639&radius=15000")
    live_count = check_markets(nearby, "openstreetmap")

    fallback = fetch_json("/api/v1/maps/markets")
    fallback_count = check_markets(fallback)
    print(f"Map API healthy: {live_count} OSM fish locations, {fallback_count} vendor/sample locations")


if __name__ == "__main__":
    main()

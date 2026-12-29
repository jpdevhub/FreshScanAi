"""Market data must identify fish locations without inventing trust scores."""

import asyncio
import sys
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI, HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from markets import _parse_overpass, get_live_markets, router, sample_markets  # noqa: E402


def test_parser_keeps_fish_places_and_way_centers_only():
    elements = [
        {
            "type": "node", "id": 1, "lat": 22.57, "lon": 88.36,
            "tags": {"amenity": "marketplace", "name": "Vegetable Market"},
        },
        {
            "type": "way", "id": 2, "center": {"lat": 22.57, "lon": 88.36},
            "tags": {"amenity": "marketplace", "name": "Fish Market"},
        },
        {
            "type": "node", "id": 3, "lat": 22.58, "lon": 88.37,
            "tags": {"shop": "seafood", "name": "Fresh Catch"},
        },
        {
            "type": "node", "id": 5, "lat": 22.58, "lon": 88.37,
            "tags": {"shop": "supermarket", "name": "Maniktala Fish Market"},
        },
        {
            "type": "node", "id": 4, "lat": 22.9, "lon": 88.36,
            "tags": {"shop": "seafood", "name": "Too Far"},
        },
    ]

    result = _parse_overpass(elements, 22.5726, 88.3639, 15_000)

    assert [market["name"] for market in result] == [
        "Fish Market", "Fresh Catch", "Maniktala Fish Market"
    ]
    assert result[0]["id"] == "osm-way-2"
    assert all(market["score"] is None and market["vendors"] is None for market in result)


def test_parser_deduplicates_and_uses_seafood_sales_tag():
    market = {
        "type": "node", "id": 12, "lat": 22.57, "lon": 88.36,
        "tags": {"amenity": "marketplace", "name": "Central Bazaar", "seafood:sales": "yes"},
    }
    result = _parse_overpass([market, market], 22.5726, 88.3639, 15_000)
    assert len(result) == 1


def test_sample_locations_are_explicitly_unrated():
    markets = sample_markets()
    assert len(markets) == 8
    assert all(market["source"] == "sample" and market["score"] is None for market in markets)


def test_live_route_rejects_invalid_coordinates():
    app = FastAPI()
    app.include_router(router)
    parameters = app.openapi()["paths"]["/api/v1/maps/markets/live"]["get"]["parameters"]
    latitude = next(param for param in parameters if param["name"] == "lat")
    assert latitude["schema"]["minimum"] == -90
    assert latitude["schema"]["maximum"] == 90


def test_provider_failure_is_reported_as_bad_gateway(monkeypatch):
    class FailingClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError("provider offline")

    monkeypatch.setattr("markets.httpx.AsyncClient", FailingClient)
    with pytest.raises(HTTPException) as error:
        asyncio.run(get_live_markets(lat=22.57, lng=88.36, radius=5000))
    assert error.value.status_code == 502

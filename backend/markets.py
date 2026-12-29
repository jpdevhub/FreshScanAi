"""Fish and seafood locations from OpenStreetMap, plus labelled local samples."""

import json
import math
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/v1/maps/markets", tags=["markets"])

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_QUERY_TEMPLATE = """
[out:json][timeout:25];
(
  nwr["shop"="seafood"]({south},{west},{north},{east});
  nwr["shop"~"^(supermarket|grocery)$"]
     ["name"~"fish market|seafood market|machh bazar|machli bazar",i]
     ({south},{west},{north},{east});
  nwr["amenity"="marketplace"]["name"~"fish|seafood|machh|machli",i]({south},{west},{north},{east});
  nwr["amenity"="marketplace"]["seafood:sales"]({south},{west},{north},{east});
);
out center;
"""
FISH_TERMS = ("fish", "seafood", "machh", "machli")


def _lat_lng_to_bbox(lat: float, lng: float, radius_m: float) -> dict[str, float]:
    """Convert a search circle to a bounded Overpass bounding box."""
    delta_lat = radius_m / 111_320
    cos_lat = max(abs(math.cos(math.radians(lat))), 0.01)
    delta_lng = radius_m / (111_320 * cos_lat)
    return {
        "south": max(-90, lat - delta_lat),
        "west": max(-180, lng - delta_lng),
        "north": min(90, lat + delta_lat),
        "east": min(180, lng + delta_lng),
    }


def _distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance, used to remove points in the bbox corners."""
    earth_radius_m = 6_371_000
    lat_delta = math.radians(lat2 - lat1)
    lng_delta = math.radians(lng2 - lng1)
    a = (
        math.sin(lat_delta / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(lng_delta / 2) ** 2
    )
    return 2 * earth_radius_m * math.asin(min(1.0, math.sqrt(a)))


def _is_fish_location(tags: dict) -> bool:
    if tags.get("shop") == "seafood":
        return True
    name = " ".join(str(tags.get(key, "")) for key in ("name", "name:en")).lower()
    if tags.get("shop") in ("supermarket", "grocery"):
        return any(
            term in name
            for term in ("fish market", "seafood market", "machh bazar", "machli bazar")
        )
    if tags.get("amenity") != "marketplace":
        return False
    seafood_sales = str(tags.get("seafood:sales", "")).lower()
    return any(term in name for term in FISH_TERMS) or seafood_sales not in ("", "no")


def _parse_overpass(
    elements: list[dict], center_lat: float, center_lng: float, radius_m: int
) -> list[dict]:
    """Normalize only fish locations; OSM data has no FreshScan trust score."""
    markets: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for element in elements:
        tags = element.get("tags") or {}
        if not _is_fish_location(tags):
            continue
        position = element.get("center") or element
        lat, lng = position.get("lat"), position.get("lon")
        if lat is None or lng is None:
            continue
        lat, lng = float(lat), float(lng)
        if _distance_m(center_lat, center_lng, lat, lng) > radius_m:
            continue
        osm_type = str(element.get("type", "node"))
        osm_id = element.get("id")
        if not isinstance(osm_id, int) or (osm_type, osm_id) in seen:
            continue
        seen.add((osm_type, osm_id))
        markets.append(
            {
                "id": f"osm-{osm_type}-{osm_id}",
                "name": tags.get("name") or tags.get("name:en") or "Seafood shop",
                "score": None,
                "lat": lat,
                "lng": lng,
                "vendors": None,
                "source": "openstreetmap",
                "address": tags.get("addr:full") or tags.get("addr:street") or "",
            }
        )
    return markets


def sample_markets() -> list[dict]:
    """Show bundled Kolkata examples when no configured vendor DB is available."""
    seed_file = Path(__file__).parent / "data" / "vendors_seed.json"
    try:
        rows = json.loads(seed_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [
        {
            "id": f"sample-{index}",
            "name": row["name"],
            "score": None,
            "lat": float(row["lat"]),
            "lng": float(row["lng"]),
            "vendors": None,
            "source": "sample",
            "address": row.get("address", ""),
        }
        for index, row in enumerate(rows)
    ]


@router.get("/live")
async def get_live_markets(
    lat: float = Query(..., ge=-90, le=90, description="Latitude of search center"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude of search center"),
    radius: int = Query(default=5000, ge=500, le=50000, description="Search radius in meters"),
):
    """Fetch fish sellers and fish-specific marketplaces near the search center."""
    query = OVERPASS_QUERY_TEMPLATE.format(**_lat_lng_to_bbox(lat, lng, radius))
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                OVERPASS_URL,
                data={"data": query},
                headers={"User-Agent": "FreshScanAI/1.0 (https://github.com/jpdevhub/FreshScanAi)"},
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
                raise ValueError("Invalid Overpass response")
            elements = data["elements"]
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Market data provider is unavailable") from exc

    markets = _parse_overpass(elements, lat, lng, radius)
    return {
        "success": True,
        "source": "openstreetmap",
        "count": len(markets),
        "lat": lat,
        "lng": lng,
        "radius_m": radius,
        "markets": markets,
    }

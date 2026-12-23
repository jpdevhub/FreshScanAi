"""Perceptual-hash cache for model outputs, backed by the Supabase scan_cache table."""

from datetime import datetime, timezone

import imagehash
from PIL import Image

MAX_DISTANCE = 4


def compute_phash(image: Image.Image) -> str:
    """Return the 64-bit pHash as a bit string, matching the bit(64) column."""
    return format(int(str(imagehash.phash(image)), 16), "064b")


def get_cached_result(client, phash: str) -> dict | None:
    """Return the closest unexpired result, or None. Never raises."""
    try:
        resp = client.rpc(
            "match_scan_cache",
            {"query_phash": phash, "max_distance": MAX_DISTANCE},
        ).execute()
        return resp.data or None
    except Exception as exc:
        print(f"Scan cache read failed: {exc}")
        return None


def store_result(client, phash: str, result: dict) -> None:
    """Save a result. Never raises."""
    try:
        client.table("scan_cache").upsert(
            {
                "phash": phash,
                "result": result,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            on_conflict="phash",
        ).execute()
    except Exception as exc:
        print(f"Scan cache write failed: {exc}")

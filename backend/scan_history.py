"""Scan history pages, with statistics that do not depend on the page."""

from typing import Any

from supabase import Client

FRESH_THRESHOLD = 65
STATS_BATCH_SIZE = 1000


def fetch_freshness_scores(db: Client, user_id: str) -> list[int]:
    """Return the freshness index of every scan the user has made.

    PostgREST caps the rows in one response (`max_rows`), so read in batches. Each
    batch starts after the last `id` read, so a scan saved meanwhile cannot make a
    row repeat. `count` is the number of rows left, including this batch.
    """
    scores: list[int] = []
    last_id: str | None = None
    while True:
        query = (
            db.table("scans")
            .select("id, freshness_index", count="exact")
            .eq("user_id", user_id)
        )
        if last_id is not None:
            query = query.gt("id", last_id)
        resp = query.order("id").limit(STATS_BATCH_SIZE).execute()
        rows = resp.data or []
        scores.extend(row.get("freshness_index") or 0 for row in rows)
        if not rows or len(rows) >= (resp.count or 0):
            return scores
        last_id = rows[-1]["id"]


def summarize_scores(scores: list[int]) -> dict[str, int]:
    """Build the `stats` object of the scan history response."""
    total = len(scores)
    if total == 0:
        return {"total_scans": 0, "avg_freshness_index": 0, "fresh_rate_percent": 0}
    fresh = sum(1 for score in scores if score >= FRESH_THRESHOLD)
    return {
        "total_scans": total,
        "avg_freshness_index": int(sum(scores) / total),
        "fresh_rate_percent": round((fresh / total) * 100),
    }


def fetch_scan_history(db: Client, user_id: str, limit: int, offset: int) -> dict[str, Any]:
    """Build the history response: one page of scans plus full-history `stats`."""
    resp = (
        db.table("scans")
        .select(
            "id, scan_display_id, species_detected, freshness_index, "
            "final_grade, market_name, timestamp, photo_urls, "
            "confidence_score, image_type"
        )
        .eq("user_id", user_id)
        .order("timestamp", desc=True)
        .range(offset, offset + limit - 1)
        .execute()
    )
    rows = resp.data or []

    return {
        "success": True,
        "count": len(rows),
        "stats": summarize_scores(fetch_freshness_scores(db, user_id)),
        "scans": [
            {
                "id": r["id"],
                "scan_display_id": r.get("scan_display_id") or r["id"][:8].upper(),
                "species_detected": r.get("species_detected") or "Rohu Carp",
                "freshness_index": r.get("freshness_index") or 0,
                "grade": r.get("final_grade") or "C",
                "is_fresh": (r.get("freshness_index") or 0) >= FRESH_THRESHOLD,
                "market_name": r.get("market_name") or "Unknown Market",
                "timestamp": r.get("timestamp"),
                "photo_url": (r.get("photo_urls") or [""])[0],
                "confidence_score": r.get("confidence_score"),
                "image_type": r.get("image_type"),
            }
            for r in rows
        ],
    }

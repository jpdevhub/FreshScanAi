"""
Validation and mapping for scan results computed in the browser (ONNX).

These values come from the client, so the server cannot verify them. They are
range and consistency checked, stored with inference_source="edge_onnx", and
never treated as a server prediction.
"""

import math
from typing import Optional

from fastapi import HTTPException

EDGE_SOURCE = "edge_onnx"
SERVER_SOURCE = "server"


def _label_for(score: float) -> str:
    # Mirrors the thresholds in src/fusionInference.js
    if score >= 0.6:
        return "Fresh"
    if score >= 0.35:
        return "Moderate"
    return "Spoiled"


def _grade_for(freshness: int) -> str:
    # Mirrors deriveGrade in src/pages/ScannerPage.tsx
    if freshness >= 92:
        return "A+"
    if freshness >= 80:
        return "A"
    if freshness >= 65:
        return "B"
    if freshness >= 50:
        return "C"
    return "D"


def parse_edge_score(
    source: Optional[str],
    freshness_label: Optional[str],
    fused_score: Optional[float],
) -> Optional[float]:
    """Return the validated edge score, or None when the server should predict."""
    if source is None or source == SERVER_SOURCE:
        return None
    if source != EDGE_SOURCE:
        raise HTTPException(status_code=422, detail="Unknown inference source.")
    if fused_score is None or not math.isfinite(fused_score) or not 0 <= fused_score <= 1:
        raise HTTPException(status_code=422, detail="fused_score must be between 0 and 1.")
    if freshness_label != _label_for(fused_score):
        raise HTTPException(status_code=422, detail="freshness_label does not match fused_score.")
    return fused_score


def edge_result_fields(score: float) -> dict:
    """Score fields of a scan, rounded the same way the scanner page rounds them."""
    freshness = math.floor(score * 100 + 0.5)  # JavaScript Math.round
    is_fresh = freshness >= 65
    return {
        "freshness_index": freshness,
        "grade": _grade_for(freshness),
        "confidence": round(score * 100, 1),
        "classification": "FRESH" if is_fresh else "SPOILED",
        "is_fresh": is_fresh,
        "consume_within_hours": max(0, int((freshness - 40) * 0.6)) if is_fresh else 0,
    }

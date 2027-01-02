"""
tests/test_ci.py — Lightweight CI smoke tests for FreshScan AI backend.

These tests run without PyTorch, model files, or a live server.
They verify pure Python logic that can be tested in isolation.
"""

import sys
import os

# Ensure the backend directory is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------------------
# INTERCEPT MOCKS (Must run BEFORE importing any app modules)
# ---------------------------------------------------------------------------
from types import SimpleNamespace
from unittest.mock import MagicMock

# Inject dummy modules into sys.modules to stop Python from loading heavy/broken packages
mock_supabase = MagicMock()
sys.modules['supabase'] = mock_supabase

mock_inference = MagicMock()
mock_inference.load_models = MagicMock()
mock_inference.predict_stream_a = MagicMock()
mock_inference.predict_stream_b = MagicMock()
sys.modules['inference'] = mock_inference

import numpy as np
import pytest


# ---------------------------------------------------------------------------
# fusion.py — pure numpy, no torch required
# ---------------------------------------------------------------------------

from fusion import apply_temperature_scaling, calculate_confidence, process_and_fuse


def test_temperature_scaling_output_sums_to_one():
    logits = np.array([1.0, 2.0, 0.5])
    probs = apply_temperature_scaling(logits)
    assert abs(probs.sum() - 1.0) < 1e-6


def test_temperature_scaling_preserves_ordering():
    logits = np.array([3.0, 1.0, 2.0])
    probs = apply_temperature_scaling(logits)
    assert probs[0] > probs[2] > probs[1]


def test_temperature_scaling_higher_temp_flattens_distribution():
    logits = np.array([3.0, 1.0, 0.5])
    low_temp = apply_temperature_scaling(logits, temperature=0.5)
    high_temp = apply_temperature_scaling(logits, temperature=5.0)
    # Higher temperature → lower max probability (flatter)
    assert high_temp.max() < low_temp.max()


def test_calculate_confidence_returns_float_in_range():
    body_probs = np.array([0.7, 0.2, 0.1])
    eye_probs = np.array([0.6, 0.1, 0.2, 0.1])
    gill_probs = np.array([0.1, 0.7, 0.1, 0.1])
    conf = calculate_confidence(body_probs, eye_probs, gill_probs)
    assert isinstance(conf, float)
    assert 0.0 <= conf <= 1.0


def test_process_and_fuse_returns_expected_keys():
    body = np.array([2.0, 1.0, 0.5])
    eye = np.array([1.5, 0.5, 0.3, 0.2])
    gill = np.array([0.3, 1.8, 0.4, 0.5])
    result = process_and_fuse(body, eye, gill)
    required_keys = {
        "final_score_percent",
        "final_grade",
        "confidence_score",
        "uncertain_prediction_flag",
        "regional_breakdown",
    }
    assert required_keys.issubset(result.keys())


def test_process_and_fuse_score_in_valid_range():
    body = np.array([2.0, 1.0, 0.5])
    eye = np.array([1.5, 0.5, 0.3, 0.2])
    gill = np.array([0.3, 1.8, 0.4, 0.5])
    result = process_and_fuse(body, eye, gill)
    assert 0.0 <= result["final_score_percent"] <= 100.0


def test_process_and_fuse_grade_is_valid():
    body = np.array([2.0, 1.0, 0.5])
    eye = np.array([1.5, 0.5, 0.3, 0.2])
    gill = np.array([0.3, 1.8, 0.4, 0.5])
    result = process_and_fuse(body, eye, gill)
    assert result["final_grade"] in {"A", "B", "C", "Spoiled"}


def test_process_and_fuse_uncertain_flag_is_bool():
    body = np.array([1.0, 1.0, 1.0])  # uniform → low confidence
    eye = np.array([1.0, 1.0, 1.0, 1.0])
    gill = np.array([1.0, 1.0, 1.0, 1.0])
    result = process_and_fuse(body, eye, gill)
    assert isinstance(result["uncertain_prediction_flag"], bool)


# ---------------------------------------------------------------------------
# auth.py — environment parsing logic, no Supabase connection needed
# ---------------------------------------------------------------------------


def test_dev_bypass_constants_are_readable():
    """Verify the module loads and the env-driven constants are accessible."""
    import auth

    assert hasattr(auth, "DEV_BYPASS_AUTH")
    assert hasattr(auth, "DEV_BYPASS_TOKEN")
    assert isinstance(auth.DEV_BYPASS_AUTH, bool)
    assert isinstance(auth.DEV_BYPASS_TOKEN, str)


# ---------------------------------------------------------------------------
# GET /api/v1/scans/history: page contents vs. full-history statistics
# ---------------------------------------------------------------------------


class FakeScansQuery:
    """Runs the query calls the endpoint makes on a list of rows, with a row cap."""

    def __init__(self, rows, max_rows):
        self.rows = rows
        self.max_rows = max_rows

    def select(self, _columns, count=None):
        self.with_count = count == "exact"
        return self

    def eq(self, column, value):
        self.rows = [row for row in self.rows if row[column] == value]
        return self

    def gt(self, column, value):
        self.rows = [row for row in self.rows if row[column] > value]
        return self

    def order(self, column, desc=False):
        self.rows = sorted(self.rows, key=lambda row: row[column], reverse=desc)
        return self

    def range(self, start, end):
        self.bounds = (start, min(end + 1, start + self.max_rows))
        return self

    def limit(self, size):
        return self.range(0, size - 1)

    def execute(self):
        start, stop = self.bounds
        return SimpleNamespace(
            data=self.rows[start:stop],
            count=len(self.rows) if self.with_count else None,
        )


def _scan_rows(user_id, scores):
    return [
        {
            "id": f"{user_id}-{i:05d}",
            "user_id": user_id,
            "freshness_index": score,
            "timestamp": f"2027-01-01T00:00:00.{i:06d}+00:00",
        }
        for i, score in enumerate(scores)
    ]


def _get_history(rows, limit=20, offset=0, max_rows=1000):
    from scan_history import fetch_scan_history

    db = SimpleNamespace(table=lambda _name: FakeScansQuery(rows, max_rows))
    return fetch_scan_history(db, "me", limit, offset)


# 25 scans, oldest first: 10 fresh (90) then 15 not fresh (40).
# Full history: average 60, fresh rate 40%.
HISTORY_SCORES = [90] * 10 + [40] * 15
HISTORY_STATS = {"total_scans": 25, "avg_freshness_index": 60, "fresh_rate_percent": 40}


@pytest.mark.parametrize(
    "limit, offset, page_scores",
    [
        (20, 0, [40] * 15 + [90] * 5),
        (10, 0, [40] * 10),
        (10, 10, [40] * 5 + [90] * 5),
        (10, 20, [90] * 5),
        (10, 50, []),
    ],
)
def test_history_stats_do_not_depend_on_the_page(limit, offset, page_scores):
    body = _get_history(_scan_rows("me", HISTORY_SCORES), limit, offset)

    assert [scan["freshness_index"] for scan in body["scans"]] == page_scores
    assert body["count"] == len(page_scores)
    assert body["stats"] == HISTORY_STATS


def test_history_stats_leave_out_other_users():
    rows = _scan_rows("me", HISTORY_SCORES) + _scan_rows("other", [100] * 30)

    assert _get_history(rows)["stats"] == HISTORY_STATS


@pytest.mark.parametrize("max_rows", [1000, 400])
def test_history_stats_read_past_the_database_row_cap(max_rows):
    rows = _scan_rows("me", [80] * 1500 + [40] * 1000)

    body = _get_history(rows, limit=20, offset=20, max_rows=max_rows)

    assert body["count"] == 20
    assert body["stats"] == {
        "total_scans": 2500, "avg_freshness_index": 64, "fresh_rate_percent": 60
    }


def test_history_stats_do_not_repeat_a_row_when_a_scan_is_added_mid_read():
    from scan_history import fetch_freshness_scores

    rows = _scan_rows("me", list(range(5)))
    early_row = {**rows[0], "id": "me-", "freshness_index": 99}
    queries = []

    def table(_name):
        # The new scan sorts before every row that the first batch returned.
        current = rows if not queries else [early_row, *rows]
        queries.append(FakeScansQuery(current, max_rows=2))
        return queries[-1]

    scores = fetch_freshness_scores(SimpleNamespace(table=table), "me")

    assert scores == [0, 1, 2, 3, 4]
    assert len(queries) == 3


def test_history_counts_a_missing_score_as_zero():
    body = _get_history(_scan_rows("me", [80, None]))

    assert body["stats"] == {
        "total_scans": 2, "avg_freshness_index": 40, "fresh_rate_percent": 50
    }


def test_empty_history_returns_zeroes():
    body = _get_history([])

    assert body["scans"] == []
    assert body["count"] == 0
    assert body["stats"] == {
        "total_scans": 0, "avg_freshness_index": 0, "fresh_rate_percent": 0
    }

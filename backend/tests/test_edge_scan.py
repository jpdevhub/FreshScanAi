"""Edge (browser) results must be saved as shown, and kept apart from server predictions."""

import io
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SUPABASE_URL", "http://localhost:54321")
os.environ.setdefault("SUPABASE_KEY", "")
# No database or torch in CI; these are replaced before main.py imports them.
sys.modules.setdefault("supabase", MagicMock())
sys.modules.setdefault("inference", MagicMock())

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

import main  # noqa: E402
from auth import get_current_user  # noqa: E402


def _jpeg() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (120, 120, 120)).save(buf, format="JPEG")
    return buf.getvalue()


class FakeDB:
    """Keeps inserted scan rows and answers the select-by-id queries."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.fail_insert = False
        self.storage = MagicMock()
        self.storage.from_.return_value.get_public_url.return_value = "http://img/scan.jpg"

    def table(self, _name: str) -> "FakeDB":
        self._pending = None
        self._filters: dict = {}
        return self

    def insert(self, row: dict) -> "FakeDB":
        self._pending = row
        return self

    def select(self, *_args: str, **_kwargs: str) -> "FakeDB":
        return self

    def eq(self, key: str, value: str) -> "FakeDB":
        self._filters[key] = value
        return self

    def limit(self, _n: int) -> "FakeDB":
        return self

    def order(self, *_args: str, **_kwargs: bool) -> "FakeDB":
        return self

    def range(self, *_args: int) -> "FakeDB":
        return self

    def execute(self) -> MagicMock:
        if self._pending is not None:
            if self.fail_insert:
                raise RuntimeError("database down")
            self.rows.append(self._pending)
        data = [r for r in self.rows if all(r.get(k) == v for k, v in self._filters.items())]
        return MagicMock(data=data, count=len(data))


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> FakeDB:
    fake = FakeDB()
    monkeypatch.setattr(main, "supabase", fake)
    monkeypatch.setattr(main, "supabase_service", fake)
    monkeypatch.setattr(main, "_models_loaded", False)
    monkeypatch.setattr(main.limiter, "enabled", False)
    main.app.dependency_overrides[get_current_user] = lambda: MagicMock(id="user-1")
    yield fake
    main.app.dependency_overrides.clear()


client = TestClient(main.app)


def _post(data: dict, image: bytes | None = None):
    files = {"image": ("scan.jpg", image or _jpeg(), "image/jpeg")}
    return client.post("/api/v1/scan-auto", data=data, files=files)


def _edge(score: str, label: str) -> dict:
    return {"source": "edge_onnx", "fused_score": score, "freshness_label": label}


@pytest.mark.parametrize(
    "score,label,freshness,grade",
    [
        ("0", "Spoiled", 0, "D"),
        ("0.35", "Moderate", 35, "D"),
        ("0.6", "Fresh", 60, "C"),
        ("0.645", "Fresh", 65, "B"),  # rounds half up, like Math.round
        ("0.915", "Fresh", 92, "A+"),
        ("1", "Fresh", 100, "A+"),
    ],
)
def test_edge_score_is_stored_and_read_back_unchanged(db, score, label, freshness, grade):
    saved = _post(_edge(score, label))
    assert saved.status_code == 200, saved.text
    scan = saved.json()["scan"]
    assert (scan["freshness_index"], scan["grade"], scan["source"]) == (
        freshness,
        grade,
        "edge_onnx",
    )

    row = db.rows[0]
    assert row["inference_source"] == "edge_onnx"
    assert row["confidence_score"] == float(score)
    assert row["biomarker_json"] == {}
    assert "vendor_id" not in row

    by_id = client.get(f"/api/v1/scans/{scan['scan_id']}").json()["scan"]
    assert (by_id["freshness_index"], by_id["grade"], by_id["source"]) == (
        freshness,
        grade,
        "edge_onnx",
    )
    history = client.get("/api/v1/scans/history").json()["scans"]
    assert history[0]["freshness_index"] == freshness


def test_edge_payload_reports_biomarkers_as_unavailable(db):
    saved = _post(_edge("0.9", "Fresh")).json()["scan"]
    by_id = client.get(f"/api/v1/scans/{saved['scan_id']}").json()["scan"]
    latest = client.get("/api/v1/scans/latest").json()["scan"]
    for scan in (saved, by_id, latest):
        assert "biomarkers" in scan
        assert scan["biomarkers"] is None


def test_server_payload_keeps_biomarkers(db):
    scan = _post({}).json()["scan"]
    by_id = client.get(f"/api/v1/scans/{scan['scan_id']}").json()["scan"]
    assert set(by_id["biomarkers"]) == {
        "gill_saturation",
        "corneal_clarity",
        "epidermal_tension",
    }


@pytest.mark.parametrize(
    "data",
    [
        {"source": "edge_onnx"},
        {"source": "edge_onnx", "freshness_label": "Fresh"},
        {"source": "edge_onnx", "fused_score": "0.9"},
        _edge("abc", "Fresh"),
        _edge("nan", "Spoiled"),
        _edge("inf", "Fresh"),
        _edge("-0.01", "Spoiled"),
        _edge("1.01", "Fresh"),
        _edge("0.9", "Spoiled"),  # label contradicts score
        _edge("0.9", "Excellent"),
        {"source": "trusted", "fused_score": "0.9", "freshness_label": "Fresh"},
    ],
)
def test_malformed_edge_metadata_is_rejected_and_not_stored(db, data):
    assert _post(data).status_code == 422
    assert db.rows == []


def test_edge_upload_must_be_an_image(db):
    assert _post(_edge("0.9", "Fresh"), image=b"not an image").status_code == 400
    assert db.rows == []


def test_edge_save_failure_is_reported(db):
    db.fail_insert = True
    assert _post(_edge("0.9", "Fresh")).status_code == 503


@pytest.mark.parametrize("data", [{}, {"source": "server", "fused_score": "0.01"}])
def test_server_prediction_ignores_client_score(db, data):
    scan = _post(data).json()["scan"]
    assert scan["freshness_index"] >= 60  # demo-mode range, not the client's 1
    assert "inference_source" not in db.rows[0]  # column default applies
    assert client.get(f"/api/v1/scans/{scan['scan_id']}").json()["scan"]["source"] == "server"


def test_public_report_excludes_edge_results(db):
    edge_id = _post(_edge("0.9", "Fresh")).json()["scan"]["scan_id"]
    server_id = _post({}).json()["scan"]["scan_id"]
    assert client.get(f"/api/v1/public/report/{edge_id}").status_code == 404
    assert client.get(f"/api/v1/public/report/{server_id}").status_code == 200

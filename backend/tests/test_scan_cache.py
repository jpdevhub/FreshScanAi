import io
from unittest.mock import MagicMock

from PIL import Image, ImageDraw

from scan_cache import compute_phash, get_cached_result, store_result


def _sample_image() -> Image.Image:
    img = Image.new("RGB", (256, 256), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse((40, 80, 200, 180), fill="gray")
    draw.polygon([(195, 130), (240, 90), (240, 170)], fill="black")
    return img


def _distance(a: str, b: str) -> int:
    return sum(x != y for x, y in zip(a, b))


def test_phash_is_64_bits():
    phash = compute_phash(_sample_image())
    assert len(phash) == 64
    assert set(phash) <= {"0", "1"}


def test_near_identical_image_is_within_threshold():
    original = _sample_image()
    buf = io.BytesIO()
    original.resize((200, 200)).save(buf, format="JPEG", quality=80)
    copy = Image.open(buf)
    assert _distance(compute_phash(original), compute_phash(copy)) <= 4


def test_cache_hit_returns_result():
    client = MagicMock()
    client.rpc.return_value.execute.return_value.data = {"image_type": "BODY"}
    assert get_cached_result(client, "0" * 64) == {"image_type": "BODY"}


def test_cache_miss_returns_none():
    client = MagicMock()
    client.rpc.return_value.execute.return_value.data = None
    assert get_cached_result(client, "0" * 64) is None


def test_errors_do_not_break_scans():
    assert get_cached_result(None, "0" * 64) is None
    store_result(None, "0" * 64, {})


def test_store_upserts_on_phash():
    client = MagicMock()
    store_result(client, "0" * 64, {"image_type": "EYE"})
    upsert = client.table.return_value.upsert
    assert upsert.call_args.kwargs["on_conflict"] == "phash"

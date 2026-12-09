import io

import pytest
from PIL import Image

from app.config import settings


@pytest.fixture(autouse=True)
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "receipts"))
    return tmp_path / "receipts"


def png_bytes(size=(1200, 800)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(200, 30, 30)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def expense(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    resp = client.post(
        f"/groups/{group_id}/expenses",
        json={"description": "Groceries", "amount_cents": 4200, "participant_ids": [alice.id, bob.id]},
        headers=alice.headers,
    )
    return alice, bob, group_id, resp.json()["id"]


def upload(client, user, group_id, expense_id, content, filename="receipt.png", content_type="image/png"):
    return client.put(
        f"/groups/{group_id}/expenses/{expense_id}/receipt",
        files={"file": (filename, content, content_type)},
        headers=user.headers,
    )


def test_upload_and_fetch_receipt(client, expense):
    alice, bob, group_id, expense_id = expense
    resp = upload(client, alice, group_id, expense_id, png_bytes())
    assert resp.status_code == 200
    assert resp.json()["has_receipt"] is True

    original = client.get(f"/groups/{group_id}/expenses/{expense_id}/receipt", headers=bob.headers)
    assert original.status_code == 200
    assert Image.open(io.BytesIO(original.content)).size == (1200, 800)

    thumb = client.get(f"/groups/{group_id}/expenses/{expense_id}/receipt?thumbnail=true", headers=bob.headers)
    assert thumb.status_code == 200
    assert max(Image.open(io.BytesIO(thumb.content)).size) == 320


def test_rejects_non_images(client, expense):
    alice, _, group_id, expense_id = expense
    resp = upload(client, alice, group_id, expense_id, b"%PDF-1.7", filename="receipt.pdf", content_type="application/pdf")
    assert resp.status_code == 415


def test_rejects_large_files(client, expense, monkeypatch):
    alice, _, group_id, expense_id = expense
    monkeypatch.setattr(settings, "max_receipt_bytes", 1000)
    assert upload(client, alice, group_id, expense_id, png_bytes()).status_code == 413


def test_missing_receipt_is_404(client, expense):
    alice, _, group_id, expense_id = expense
    assert client.get(f"/groups/{group_id}/expenses/{expense_id}/receipt", headers=alice.headers).status_code == 404


def test_non_member_cannot_upload(client, expense, make_user):
    _, _, group_id, expense_id = expense
    mallory = make_user("mallory")
    assert upload(client, mallory, group_id, expense_id, png_bytes()).status_code == 404

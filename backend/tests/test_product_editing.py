"""A pharmacy edits its own products and uploads product photos (admins can only look)."""
from pathlib import Path

from app.core.config import get_settings
from tests.conftest import PDF_BYTES

JPG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 32


def upload(client, headers, product_id=1, data=JPG_BYTES, name="photo.jpg", credit=None):
    form = {"image_credit": credit} if credit is not None else None
    return client.post(f"/seller/products/{product_id}/image", headers=headers,
                       files={"file": (name, data, "image/jpeg")}, data=form)


def stored_file(url: str) -> Path:
    return Path(get_settings().product_image_dir) / url.rsplit("/", 1)[1]


# ---- editing ---------------------------------------------------------------
def test_pharmacy_can_edit_every_field(client, admin, pharmacist):
    cat = client.post("/admin/categories", json={"name": "Pain relief"}, headers=admin).json()
    r = client.patch("/seller/products/1", headers=pharmacist, json={
        "name": "Paracetamol 500 mg", "active_ingredient": "Acetaminophen", "category_id": cat["id"],
        "price": "12.50", "stock_quantity": 42, "is_controlled": True, "leaflet_text": "New leaflet.",
    })
    assert r.status_code == 200, r.text
    p = client.get("/products/1").json()
    assert p["name"] == "Paracetamol 500 mg"
    assert p["active_ingredient"] == "Acetaminophen"
    assert p["category_id"] == cat["id"]
    assert p["price"] == "12.50"
    assert p["stock_quantity"] == 42
    assert p["is_controlled"] is True
    assert p["leaflet_text"] == "New leaflet."


def test_edit_only_changes_sent_fields(client, admin, pharmacist):
    client.patch("/seller/products/1", headers=pharmacist, json={"stock_quantity": 3})
    p = client.get("/products/1").json()
    assert p["stock_quantity"] == 3 and p["name"] == "Paracetamol" and p["price"] == "10.00"


def test_edit_is_written_to_audit_log(client, admin, pharmacist):
    client.patch("/seller/products/1", headers=pharmacist, json={"name": "Renamed"})
    logs = client.get("/admin/audit-logs", headers=admin).json()
    assert any(l["action"] == "UPDATE" and l["entity"] == "product" and "name" in l["detail"] for l in logs)


def test_edit_rejects_bad_values(client, admin, pharmacist):
    for body in ({"name": ""}, {"name": None}, {"price": "-1"}, {"stock_quantity": -5},
                 {"price": None}, {"is_controlled": None}):
        assert client.patch("/seller/products/1", headers=pharmacist, json=body).status_code == 422, body


def test_edit_rejects_unknown_category(client, admin, pharmacist):
    r = client.patch("/seller/products/1", headers=pharmacist, json={"category_id": 999})
    assert r.status_code == 400


def test_category_can_be_cleared(client, admin, pharmacist):
    cat = client.post("/admin/categories", json={"name": "X"}, headers=admin).json()
    client.patch("/seller/products/1", headers=pharmacist, json={"category_id": cat["id"]})
    r = client.patch("/seller/products/1", headers=pharmacist, json={"category_id": None})
    assert r.status_code == 200 and r.json()["category_id"] is None


def test_edit_unknown_product_404(client, admin, pharmacist):
    assert client.patch("/seller/products/999", headers=pharmacist, json={"name": "x"}).status_code == 404


def test_admin_list_includes_hidden_products(client, admin, pharmacist):
    client.patch("/seller/products/1", headers=pharmacist, json={"is_active": False})
    shop_ids = [p["id"] for p in client.get("/products").json()]
    admin_list = client.get("/admin/products", headers=admin).json()
    assert 1 not in shop_ids
    assert {p["id"] for p in admin_list} == {1, 2}
    hidden = next(p for p in admin_list if p["id"] == 1)
    assert hidden["is_active"] is False and "leaflet_text" in hidden
    # ...and it can be shown again
    client.patch("/seller/products/1", headers=pharmacist, json={"is_active": True})
    assert 1 in [p["id"] for p in client.get("/products").json()]


def test_only_the_own_pharmacy_can_edit_or_upload(client, customer, admin):
    # a customer can't; an admin can see products but not change them (each pharmacy manages its own)
    for who in (customer, admin):
        assert client.patch("/seller/products/1", headers=who, json={"name": "x"}).status_code == 403
        assert upload(client, who).status_code == 403
        assert client.delete("/seller/products/1/image", headers=who).status_code == 403
        assert client.patch("/admin/products/1", headers=who, json={"name": "x"}).status_code in (403, 404, 405)
    assert client.get("/admin/products", headers=customer).status_code == 403
    assert upload(client, {}).status_code == 401


# ---- photo upload ----------------------------------------------------------
def test_upload_photo_sets_url_and_is_served(client, admin, pharmacist):
    r = upload(client, pharmacist, credit="Photo: me")
    assert r.status_code == 200, r.text
    url = r.json()["image_url"]
    assert url.startswith("/media/products/") and url.endswith(".jpg")
    assert r.json()["image_credit"] == "Photo: me"
    # the shop sees it, and the file is downloadable
    assert client.get("/products/1").json()["image_url"] == url
    got = client.get(url)
    assert got.status_code == 200 and got.content == JPG_BYTES


def test_png_and_webp_accepted(client, admin, pharmacist):
    assert upload(client, pharmacist, data=PNG_BYTES, name="a.png").json()["image_url"].endswith(".png")
    assert upload(client, pharmacist, data=WEBP_BYTES, name="a.webp").json()["image_url"].endswith(".webp")


def test_file_name_from_user_is_not_used(client, admin, pharmacist):
    url = upload(client, pharmacist, name="../../evil.jpg").json()["image_url"]
    assert "evil" not in url and ".." not in url


def test_wrong_file_type_rejected(client, admin, pharmacist):
    for data, name in ((PDF_BYTES, "x.jpg"), (b"<svg onload=alert(1)></svg>", "x.svg"), (b"MZ\x90\x00", "x.png")):
        assert upload(client, pharmacist, data=data, name=name).status_code == 415
    assert upload(client, pharmacist, data=b"").status_code == 415


def test_too_large_photo_rejected(client, admin, pharmacist):
    big = JPG_BYTES + b"\x00" * (5 * 1024 * 1024)
    assert upload(client, pharmacist, data=big).status_code == 413


def test_new_photo_replaces_and_deletes_old_file(client, admin, pharmacist):
    first = upload(client, pharmacist).json()["image_url"]
    second = upload(client, pharmacist, data=PNG_BYTES).json()["image_url"]
    assert first != second
    assert not stored_file(first).exists()
    assert stored_file(second).exists()
    assert client.get(first).status_code == 404


def test_new_photo_clears_old_credit(client, admin, pharmacist):
    client.patch("/seller/products/1", headers=pharmacist, json={"image_url": "/products/x.jpg", "image_credit": "Old"})
    r = upload(client, pharmacist)
    assert r.json()["image_credit"] is None


def test_remove_photo(client, admin, pharmacist):
    url = upload(client, pharmacist, credit="me").json()["image_url"]
    r = client.delete("/seller/products/1/image", headers=pharmacist)
    assert r.status_code == 200
    assert r.json()["image_url"] is None and r.json()["image_credit"] is None
    assert not stored_file(url).exists()


def test_built_in_photo_address_is_only_cleared(client, admin, pharmacist):
    # A built-in photo lives in the frontend, not in our folder: removing it only clears the address.
    client.patch("/seller/products/1", headers=pharmacist, json={"image_url": "/products/panado.jpg"})
    r = client.delete("/seller/products/1/image", headers=pharmacist)
    assert r.status_code == 200 and r.json()["image_url"] is None


def test_upload_for_unknown_product_404(client, admin, pharmacist):
    assert upload(client, pharmacist, product_id=999).status_code == 404


def test_upload_is_written_to_audit_log(client, admin, pharmacist):
    upload(client, pharmacist)
    client.delete("/seller/products/1/image", headers=pharmacist)
    actions = [l["action"] for l in client.get("/admin/audit-logs", headers=admin).json()]
    assert "UPLOAD_IMAGE" in actions and "REMOVE_IMAGE" in actions


def test_prescriptions_are_not_public(client):
    # The public /media folder only holds product photos.
    assert client.get("/media/prescriptions/x.pdf").status_code == 404

"""Payment methods (card / cash on delivery) and expected delivery dates inside Türkiye."""
from datetime import date, datetime

import pytest

from app.services import delivery, payment
from tests.conftest import PDF_BYTES

NEXT_YEAR = date.today().year + 1
SHIPPING = {"full_name": "Ayşe Yılmaz", "phone": "0532 123 45 67", "city": "izmir",
            "district": "Karşıyaka", "address": "Atatürk Cd. No:10 D:3"}


def card(number="4242 4242 4242 4242", month=12, year=NEXT_YEAR, cvv="123"):
    return {"method": "CARD", "card": {"holder_name": "Ayşe Yılmaz", "number": number,
                                       "expiry_month": month, "expiry_year": year, "cvv": cvv}}


COD = {"method": "CASH_ON_DELIVERY"}


def checkout(client, headers, product_id=1, qty=1, shipping=SHIPPING):
    body = {"items": [{"product_id": product_id, "quantity": qty}]}
    if shipping is not None:
        body["shipping"] = shipping
    return client.post("/orders/checkout", json=body, headers=headers)


# ---- delivery estimate (pure functions) -------------------------------------
def tr(y, m, d, hh=10):
    return datetime(y, m, d, hh, 0, tzinfo=delivery.TR_TZ)


def test_all_81_provinces_have_a_zone():
    assert len(delivery.PROVINCES) == 81
    assert delivery.zone_of("İstanbul") == 1 and delivery.zone_of("Van") == 4


@pytest.mark.parametrize("typed", ["istanbul", "ISTANBUL", "İstanbul", " Istanbul "])
def test_city_names_are_normalised(typed):
    assert delivery.normalise_city(typed) == "İstanbul"


def test_unknown_city_uses_slowest_zone():
    assert delivery.normalise_city("Berlin") is None
    assert delivery.zone_of("Berlin") == 4


def test_istanbul_next_working_day():
    # Tuesday 1 Dec 2026, 10:00 -> leaves today, arrives Wednesday
    e = delivery.estimate("İstanbul", "normal", start=tr(2026, 12, 1))
    assert (e.earliest, e.latest) == (date(2026, 12, 2), date(2026, 12, 2))


def test_after_cutoff_and_sunday_are_skipped():
    # Saturday 5 Dec 2026 16:00 (after 15:00) -> leaves Monday 7th, arrives Tuesday 8th
    e = delivery.estimate("İstanbul", "normal", start=tr(2026, 12, 5, 16))
    assert e.earliest == date(2026, 12, 8)


def test_public_holiday_is_skipped():
    # Wednesday 28 Oct 2026 10:00 -> leaves 28th; 29 Oct (Republic Day) is skipped -> arrives 30th
    e = delivery.estimate("İstanbul", "normal", start=tr(2026, 10, 28))
    assert e.earliest == date(2026, 10, 30)


def test_order_types_take_longer():
    start = tr(2026, 12, 1)
    normal = delivery.estimate("Van", "normal", start=start)
    rx = delivery.estimate("Van", "prescription", start=start)
    imp = delivery.estimate("Van", "import", start=start)
    assert normal.earliest < rx.earliest < imp.earliest
    assert normal.latest < rx.latest < imp.latest
    assert (imp.latest - imp.earliest).days >= 10


def test_far_zone_is_slower_than_near_zone():
    start = tr(2026, 12, 1)
    assert delivery.estimate("Ankara", start=start).latest < delivery.estimate("Hakkari", start=start).latest


def test_estimate_endpoint(client):
    r = client.get("/delivery/estimate", params={"city": "ankara", "order_type": "prescription"})
    assert r.status_code == 200
    body = r.json()
    assert body["city"] == "Ankara" and body["zone"] == 2 and body["earliest"] <= body["latest"]
    assert client.get("/delivery/estimate", params={"city": "Paris"}).status_code == 422
    assert client.get("/delivery/estimate", params={"city": "Ankara", "order_type": "x"}).status_code == 422
    assert len(client.get("/delivery/cities").json()) == 81


# ---- card checks -------------------------------------------------------------
def test_luhn_and_brands():
    assert payment.luhn_ok("4242424242424242")
    assert not payment.luhn_ok("4242424242424241")
    assert payment.card_brand("4242424242424242") == "Visa"
    assert payment.card_brand("5555555555554444") == "Mastercard"
    assert payment.card_brand("9792000000000001") == "Troy"


# ---- checkout + pay ------------------------------------------------------------
def test_checkout_saves_address_and_shows_estimate(client, customer):
    r = checkout(client, customer)
    assert r.status_code == 201
    o = r.json()
    assert o["shipping_city"] == "İzmir" and o["shipping_phone"] == "05321234567"
    assert o["delivery_estimate"]["city"] == "İzmir"
    assert o["payment_method"] is None and o["is_paid"] is False


@pytest.mark.parametrize("field,value", [("city", "London"), ("phone", "12345"), ("address", "x")])
def test_checkout_rejects_bad_address(client, customer, field, value):
    assert checkout(client, customer, shipping={**SHIPPING, field: value}).status_code == 422


def test_prescription_order_estimate_counts_review(client, customer):
    normal = checkout(client, customer, 1).json()["delivery_estimate"]
    rx = checkout(client, customer, 2).json()["delivery_estimate"]
    assert rx["order_type"] == "prescription" and rx["earliest"] > normal["earliest"]


def test_pay_by_card_stores_only_last4(client, customer):
    oid = checkout(client, customer).json()["id"]
    r = client.post(f"/orders/{oid}/pay", json=card(), headers=customer)
    assert r.status_code == 200
    o = r.json()
    assert o["status"] == "PAID" and o["payment_method"] == "CARD" and o["is_paid"] is True
    assert o["card_brand"] == "Visa" and o["card_last4"] == "4242"
    assert "4242424242424242" not in r.text
    assert o["delivery_estimate"]["explanation"] == "Fixed when the order was confirmed."


@pytest.mark.parametrize("bad", [
    card(number="4242 4242 4242 4241"),   # fails Luhn
    card(month=1, year=2020),             # expired
    card(cvv="12"),                       # short CVV
    {"method": "CARD"},                   # no card details
    {"method": "BITCOIN"},
])
def test_bad_card_is_rejected(client, customer, bad):
    oid = checkout(client, customer).json()["id"]
    assert client.post(f"/orders/{oid}/pay", json=bad, headers=customer).status_code == 422
    assert client.get(f"/orders/{oid}", headers=customer).json()["status"] == "READY_FOR_PAYMENT"


def test_declined_test_card_changes_nothing(client, customer):
    oid = checkout(client, customer, 1, 3).json()["id"]
    r = client.post(f"/orders/{oid}/pay", json=card(number="4000 0000 0000 0002"), headers=customer)
    assert r.status_code == 402
    assert client.get(f"/orders/{oid}", headers=customer).json()["status"] == "READY_FOR_PAYMENT"
    assert client.get("/products/1").json()["stock_quantity"] == 10


def test_cash_on_delivery_full_flow(client, customer, admin):
    oid = checkout(client, customer, 1, 2).json()["id"]
    o = client.post(f"/orders/{oid}/pay", json=COD, headers=customer).json()
    assert o["status"] == "CONFIRMED_COD" and o["payment_method"] == "CASH_ON_DELIVERY"
    assert o["is_paid"] is False and o["card_last4"] is None
    assert client.get("/products/1").json()["stock_quantity"] == 8  # stock reserved

    assert client.post(f"/admin/orders/{oid}/ship", headers=admin).json()["status"] == "SHIPPED"
    o = client.post(f"/admin/orders/{oid}/deliver", headers=admin).json()
    assert o["status"] == "DELIVERED" and o["is_paid"] is True and o["delivered_at"]


def test_cash_on_delivery_still_needs_prescription_approval(client, customer, pharmacist):
    oid = checkout(client, customer, 2).json()["id"]
    assert client.post(f"/orders/{oid}/pay", json=COD, headers=customer).status_code == 409
    client.post(f"/orders/{oid}/prescription", headers=customer,
                files={"file": ("rx.pdf", PDF_BYTES, "application/pdf")})
    assert client.post(f"/orders/{oid}/pay", json=COD, headers=customer).status_code == 409
    client.post(f"/prescriptions/orders/{oid}/review", json={"approve": True}, headers=pharmacist)
    assert client.post(f"/orders/{oid}/pay", json=COD, headers=customer).json()["status"] == "CONFIRMED_COD"


def test_cannot_pay_twice(client, customer):
    oid = checkout(client, customer).json()["id"]
    client.post(f"/orders/{oid}/pay", json=COD, headers=customer)
    assert client.post(f"/orders/{oid}/pay", json=card(), headers=customer).status_code == 409


def test_only_admin_lists_orders_and_delivers(client, customer, admin):
    oid = checkout(client, customer).json()["id"]
    assert client.get("/admin/orders", headers=customer).status_code == 403
    assert [o["id"] for o in client.get("/admin/orders", headers=admin).json()] == [oid]
    assert client.get("/admin/orders", params={"status": "PAID"}, headers=admin).json() == []
    assert client.post(f"/admin/orders/{oid}/deliver", headers=customer).status_code == 403
    assert client.post(f"/admin/orders/{oid}/deliver", headers=admin).status_code == 409  # not shipped yet


def test_import_request_has_delivery_estimate(client, customer, admin):
    r = client.post("/import-requests", headers=customer,
                    json={"medicine_name": "Rare Med", "city": "erzurum"})
    assert r.status_code == 201
    est = r.json()["delivery_estimate"]
    assert r.json()["city"] == "Erzurum" and est["order_type"] == "import" and est["zone"] == 4
    rid = r.json()["id"]
    r = client.patch(f"/admin/import-requests/{rid}", headers=admin, json={"status": "FULFILLED"})
    assert r.json()["delivery_estimate"] is None
    bad = client.post("/import-requests", headers=customer, json={"medicine_name": "X", "city": "Rome"})
    assert bad.status_code == 422


def test_2027_bayram_is_skipped():
    # Monday 8 March 2027 10:00 -> leaves the 8th; 9-11 March is Ramazan Bayramı -> arrives Friday 12th
    e = delivery.estimate("İstanbul", "normal", start=tr(2027, 3, 8))
    assert e.earliest == date(2027, 3, 12)

"""Delivery fee: E-Pharma ships every order and charges a fee, free from a cart amount (500 TL by default)."""
from decimal import Decimal

from app.core.database import SessionLocal
from app.models import Pharmacy, PharmacyStatus, Product, User

SHIP = {"full_name": "Ayşe Yılmaz", "phone": "0532 123 45 67", "city": "Ankara", "district": "Çankaya",
        "address": "Atatürk Blv. No 5"}


def _checkout(client, customer, items):
    r = client.post("/orders/checkout-split", headers=customer, json={"items": items, "shipping": SHIP})
    assert r.status_code == 201, r.text
    return r.json()


def test_public_fee_defaults(client):
    assert client.get("/delivery/fee").json() == {"fee": "49.90", "free_over": "500.00"}


def test_small_cart_pays_the_fee(client, customer):
    o = _checkout(client, customer, [{"product_id": 1, "quantity": 2}])[0]  # 2 x 10 TL
    assert Decimal(o["subtotal"]) == Decimal("20.00")
    assert Decimal(o["delivery_fee"]) == Decimal("49.90")
    assert Decimal(o["total"]) == Decimal("69.90")


def test_cart_over_the_limit_is_free(client, customer):
    o = _checkout(client, customer, [{"product_id": 1, "quantity": 10}, {"product_id": 2, "quantity": 5}])[0]  # 100 + 250
    assert Decimal(o["delivery_fee"]) == Decimal("49.90")  # 350 TL < 500
    db = SessionLocal()
    db.get(Product, 1).stock_quantity = 100
    db.commit(); db.close()
    o = _checkout(client, customer, [{"product_id": 1, "quantity": 50}])[0]  # 500 TL
    assert Decimal(o["delivery_fee"]) == Decimal("0.00")
    assert Decimal(o["total"]) == Decimal("500.00")


def test_commission_is_on_products_only(client, customer):
    o = _checkout(client, customer, [{"product_id": 1, "quantity": 2}])[0]
    paid = client.post(f"/orders/{o['id']}/pay", headers=customer, json={"method": "CASH_ON_DELIVERY"}).json()
    assert Decimal(paid["commission_amount"]) == Decimal("3.00")  # 15% of 20 TL, not of 69.90
    assert Decimal(paid["pharmacy_earning"]) == Decimal("17.00")


def test_one_fee_per_cart_when_split_between_pharmacies(client, customer):
    db = SessionLocal()
    from app.core.security import hash_password
    from app.models import Role
    owner = User(email="second@t.io", full_name="Second", password_hash=hash_password("Password123"), role=Role.PHARMACIST)
    db.add(owner); db.flush()
    ph = Pharmacy(owner_id=owner.id, name="Second", licence_number="34-X-1", phone="02120000000", city="İstanbul",
                  district="Şişli", address="Somewhere 1", latitude=41.0, longitude=29.0, status=PharmacyStatus.APPROVED)
    db.add(ph); db.flush()
    db.add(Product(name="Other", active_ingredient="X", price=Decimal("15.00"), stock_quantity=5,
                   is_controlled=False, leaflet_text="-", pharmacy_id=ph.id))
    db.commit()
    other = db.query(Product).filter_by(name="Other").one().id
    db.close()
    orders = _checkout(client, customer, [{"product_id": 1, "quantity": 1}, {"product_id": other, "quantity": 1}])
    assert len(orders) == 2
    assert sorted(Decimal(o["delivery_fee"]) for o in orders) == [Decimal("0.00"), Decimal("49.90")]


def test_admin_changes_the_fee(client, admin, customer):
    r = client.put("/admin/delivery-fee", headers=admin, json={"fee": "39.90", "free_over": "300.00"})
    assert r.status_code == 200
    assert client.get("/delivery/fee").json() == {"fee": "39.90", "free_over": "300.00"}
    assert client.put("/admin/delivery-fee", headers=customer, json={"fee": "0", "free_over": "0"}).status_code == 403
    o = _checkout(client, customer, [{"product_id": 1, "quantity": 2}])[0]
    assert Decimal(o["delivery_fee"]) == Decimal("39.90")

"""Marketplace: verified pharmacies, Trendyol-style offers, split orders and the platform commission."""
from decimal import Decimal

from sqlalchemy import create_engine, inspect, text

from app.core.schema_upgrade import add_missing_columns
from tests.conftest import PDF_BYTES, PNG_BYTES, login

SHIPPING = {"full_name": "Ayşe Yılmaz", "phone": "0532 123 45 67", "city": "İstanbul",
            "district": "Kadıköy", "address": "Moda Cd. 1, Daire 2"}
CARD = {"method": "CARD", "card": {"holder_name": "Ayşe Yılmaz", "number": "4242 4242 4242 4242",
                                   "expiry_month": 12, "expiry_year": 2035, "cvv": "123"}}
STORE = {"name": "Moda Eczanesi", "licence_number": "34-ECZ-7788", "phone": "0216 345 67 89",
         "city": "istanbul", "district": "Kadıköy", "address": "Moda Cd. 45, Kadıköy",
         "latitude": "40.987", "longitude": "29.026"}
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 20


def apply(client, email="zeynep@t.io", **over):
    data = {"full_name": "Zeynep Arslan", "email": email, "password": "Password123", **STORE, **over}
    files = {"diploma": ("diploma.pdf", PDF_BYTES, "application/pdf"),
             "licence": ("ruhsat.jpg", JPG, "image/jpeg")}
    return client.post("/seller/register", data=data, files=files)


def approved_seller(client, admin, email="zeynep@t.io"):
    r = apply(client, email)
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    r = client.post(f"/admin/pharmacies/{pid}/decision", headers=admin, json={"status": "APPROVED"})
    assert r.status_code == 200, r.text
    return pid, login(client, email)


def add_product(client, headers, name="Paracetamol", price="8.50", stock=20, controlled=False):
    r = client.post("/seller/products", headers=headers, json={
        "name": name, "active_ingredient": "x", "price": price, "stock_quantity": stock,
        "is_controlled": controlled, "leaflet_text": "leaflet"})
    assert r.status_code == 201, r.text
    return r.json()


def test_old_products_move_to_a_verified_house_pharmacy(client, pharmacist):
    me = client.get("/seller/me", headers=pharmacist).json()
    assert me["status"] == "APPROVED"
    products = client.get("/products").json()
    assert {p["pharmacy_id"] for p in products} == {me["id"]}
    assert products[0]["pharmacy_name"] == me["name"]


def test_new_pharmacist_waits_for_admin_approval(client):
    r = apply(client)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "PENDING" and body["city"] == "İstanbul" and body["phone"] == "02163456789"
    assert {d["kind"] for d in body["documents"]} == {"diploma", "licence"}
    h = login(client, "zeynep@t.io")  # can log in...
    assert client.get("/seller/me", headers=h).json()["status"] == "PENDING"
    # ...but cannot sell or see orders and prescriptions until verified
    for url in ("/seller/products", "/seller/orders", "/seller/earnings", "/prescriptions/queue"):
        r = client.get(url, headers=h)
        assert r.status_code == 403 and "not verified" in r.json()["detail"], url
    # and does not appear in the public list
    assert all(p["name"] != "Moda Eczanesi" for p in client.get("/pharmacies").json())


def test_application_checks_documents_and_location(client):
    bad = client.post("/seller/register", data={"full_name": "Z A", "email": "z@t.io", "password": "Password123",
                                                **STORE},
                      files={"diploma": ("d.txt", b"hello", "text/plain"),
                             "licence": ("l.pdf", PDF_BYTES, "application/pdf")})
    assert bad.status_code == 415
    assert apply(client, latitude="51.5").status_code == 422  # London is not in Türkiye
    assert apply(client, city="Paris").status_code == 422
    r = client.post("/seller/register", data={"full_name": "Z A", "email": "z@t.io", "password": "Password123",
                                              **STORE}, files={"diploma": ("d.pdf", PDF_BYTES, "application/pdf")})
    assert r.status_code == 422  # the licence is required
    assert apply(client, email="admin@t.io").status_code == 409


def test_register_cannot_become_admin(client):
    r = apply(client, role="admin")
    assert r.status_code == 201
    assert login(client, "zeynep@t.io")
    me = client.get("/auth/me", headers=login(client, "zeynep@t.io")).json()
    assert me["role"] == "pharmacist"


def test_reject_needs_reason_and_pharmacist_can_apply_again(client, admin):
    pid = apply(client).json()["id"]
    url = f"/admin/pharmacies/{pid}/decision"
    assert client.post(url, headers=admin, json={"status": "REJECTED"}).status_code == 422
    r = client.post(url, headers=admin, json={"status": "REJECTED", "note": "Licence photo is unreadable"})
    assert r.status_code == 200 and r.json()["status"] == "REJECTED"
    h = login(client, "zeynep@t.io")
    assert client.get("/seller/me", headers=h).json()["admin_note"] == "Licence photo is unreadable"
    r = client.post("/seller/apply", headers=h, data=STORE,
                    files={"licence": ("ruhsat.png", PNG_BYTES, "image/png")})
    assert r.status_code == 200 and r.json()["status"] == "PENDING" and len(r.json()["documents"]) == 3


def test_only_admins_decide_and_see_documents(client, admin, pharmacist, customer):
    pid = apply(client).json()["id"]
    for h in (pharmacist, customer):
        assert client.post(f"/admin/pharmacies/{pid}/decision", headers=h, json={"status": "APPROVED"}).status_code == 403
        assert client.get("/admin/pharmacies", headers=h).status_code == 403
    doc = client.get(f"/admin/pharmacies/{pid}", headers=admin).json()["documents"][0]
    r = client.get(f"/admin/pharmacy-documents/{doc['id']}/file", headers=admin)
    assert r.status_code == 200 and r.content == PDF_BYTES
    assert client.get(f"/seller/documents/{doc['id']}/file", headers=pharmacist).status_code == 404
    assert client.get(f"/seller/documents/{doc['id']}/file", headers=login(client, "zeynep@t.io")).status_code == 200


def test_same_medicine_from_two_pharmacies_is_one_listing(client, admin):
    pid, h = approved_seller(client, admin)
    mine = add_product(client, h, name="paracetamol ", price="8.50")
    assert mine["pharmacy_id"] == pid
    cat = client.get("/catalogue").json()
    para = [c for c in cat if c["name"].strip().lower() == "paracetamol"]
    assert len(para) == 1  # one card in the shop...
    assert para[0]["offer_count"] == 2 and Decimal(para[0]["min_price"]) == Decimal("8.50")
    assert para[0]["id"] == mine["id"]  # ...showing the cheapest offer
    offers = client.get(f"/products/{mine['id']}/offers").json()
    assert [Decimal(o["price"]) for o in offers] == [Decimal("8.50"), Decimal("10.00")]
    assert len(client.get(f"/products?pharmacy_id={pid}").json()) == 1
    stores = client.get("/pharmacies").json()
    assert any(s["id"] == pid and s["product_count"] == 1 and s["latitude"] == 40.987 for s in stores)


def test_pharmacist_manages_only_own_products(client, admin, pharmacist):
    pid, h = approved_seller(client, admin)
    house_product = client.get("/products").json()[0]["id"]
    assert client.patch(f"/seller/products/{house_product}", headers=h, json={"price": "1"}).status_code == 404
    mine = add_product(client, h)
    assert client.patch(f"/seller/products/{mine['id']}", headers=pharmacist, json={"price": "1"}).status_code == 404
    r = client.patch(f"/seller/products/{mine['id']}", headers=h, json={"stock_quantity": 3})
    assert r.status_code == 200 and r.json()["stock_quantity"] == 3
    # pharmacy_id in the body is ignored: it always goes to your own store
    r = client.post("/seller/products", headers=h, json={"name": "X", "active_ingredient": "x", "price": "1",
                                                         "stock_quantity": 1, "pharmacy_id": 1})
    assert r.json()["pharmacy_id"] == pid


def test_mixed_cart_splits_into_one_order_per_pharmacy(client, admin, customer):
    pid, h = approved_seller(client, admin)
    mine = add_product(client, h)
    items = [{"product_id": 1, "quantity": 1}, {"product_id": mine["id"], "quantity": 2}]
    assert client.post("/orders/checkout", headers=customer, json={"items": items}).status_code == 409
    r = client.post("/orders/checkout-split", headers=customer, json={"items": items, "shipping": SHIPPING})
    assert r.status_code == 201, r.text
    orders = r.json()
    assert len(orders) == 2
    assert {o["pharmacy_id"] for o in orders} == {1, pid} or len({o["pharmacy_id"] for o in orders}) == 2
    assert all(o["status"] == "READY_FOR_PAYMENT" and o["shipping_district"] == "Kadıköy" for o in orders)


def test_commission_is_fixed_at_payment_and_shown_to_everyone(client, admin, customer):
    pid, h = approved_seller(client, admin)
    mine = add_product(client, h, price="100.00")
    o = client.post("/orders/checkout", headers=customer, json={"items": [{"product_id": mine["id"], "quantity": 2}],
                                                              "shipping": SHIPPING}).json()
    paid = client.post(f"/orders/{o['id']}/pay", headers=customer, json=CARD).json()
    assert Decimal(paid["commission_rate"]) == 15
    assert Decimal(paid["commission_amount"]) == Decimal("30.00")
    assert Decimal(paid["pharmacy_earning"]) == Decimal("170.00")
    # a new rate only applies to later sales
    assert client.put("/admin/commission", headers=admin, json={"rate": "10"}).json()["rate"] in ("10", "10.00", 10)
    e = client.get("/seller/earnings", headers=h).json()
    assert Decimal(e["sales"]) == 200 and Decimal(e["commission"]) == 30 and Decimal(e["payout"]) == 170
    assert Decimal(e["commission_rate"]) == 10 and e["open_orders"] == 1
    s = client.get("/admin/sales", headers=admin).json()
    row = next(r for r in s["pharmacies"] if r["pharmacy_id"] == pid)
    assert Decimal(row["commission"]) == 30 and row["items_sold"] == 2
    assert Decimal(s["commission"]) == 30
    # the admin sees every pharmacy's orders, and can filter by pharmacy
    all_orders = client.get(f"/admin/orders?pharmacy_id={pid}", headers=admin).json()
    assert [x["id"] for x in all_orders] == [o["id"]] and all_orders[0]["pharmacy_name"] == "Moda Eczanesi"
    assert client.put("/admin/commission", headers=h, json={"rate": "1"}).status_code == 403
    assert client.put("/admin/commission", headers=admin, json={"rate": "80"}).status_code == 422


def test_each_pharmacy_reviews_only_its_own_orders_and_e_pharma_ships(client, admin, customer, pharmacist):
    pid, h = approved_seller(client, admin)
    rx = add_product(client, h, name="Strong Med", controlled=True)
    o = client.post("/orders/checkout", headers=customer,
                    json={"items": [{"product_id": rx["id"], "quantity": 1}]}).json()
    assert o["status"] == "AWAITING_PRESCRIPTION"
    client.post(f"/orders/{o['id']}/prescription", headers=customer,
                files={"file": ("rx.pdf", PDF_BYTES, "application/pdf")})
    # the house pharmacist does not see it and cannot review it or open the file
    assert client.get("/prescriptions/queue", headers=pharmacist).json() == []
    assert client.post(f"/prescriptions/orders/{o['id']}/review", headers=pharmacist,
                       json={"approve": True}).status_code == 404
    pres = client.get(f"/orders/{o['id']}", headers=customer).json()["prescription"]["id"]
    assert client.get(f"/prescriptions/{pres}/file", headers=pharmacist).status_code == 404
    # the selling pharmacy does
    assert [x["id"] for x in client.get("/prescriptions/queue", headers=h).json()] == [o["id"]]
    assert client.get(f"/prescriptions/{pres}/file", headers=h).status_code == 200
    r = client.post(f"/prescriptions/orders/{o['id']}/review", headers=h, json={"approve": True})
    assert r.json()["status"] == "APPROVED"
    client.post(f"/orders/{o['id']}/pay", headers=customer, json={"method": "CASH_ON_DELIVERY"})
    # the pharmacy sees its order but does not ship it: E-Pharma does (like Trendyol)
    assert [x["id"] for x in client.get("/seller/orders", headers=h).json()] == [o["id"]]
    assert client.post(f"/seller/orders/{o['id']}/ship", headers=h).status_code in (404, 405)
    assert client.post(f"/admin/orders/{o['id']}/ship", headers=h).status_code == 403
    assert client.post(f"/admin/orders/{o['id']}/ship", headers=admin).json()["status"] == "SHIPPED"
    assert client.post(f"/admin/orders/{o['id']}/deliver", headers=admin).json()["status"] == "DELIVERED"


def test_suspended_pharmacy_disappears_from_the_shop(client, admin, customer):
    pid, h = approved_seller(client, admin)
    mine = add_product(client, h, name="Only Here")
    assert client.get(f"/products/{mine['id']}").status_code == 200
    r = client.post(f"/admin/pharmacies/{pid}/decision", headers=admin,
                    json={"status": "SUSPENDED", "note": "Licence expired"})
    assert r.status_code == 200
    assert client.get(f"/products/{mine['id']}").status_code == 404
    assert all(c["name"] != "Only Here" for c in client.get("/catalogue").json())
    assert client.post("/orders/checkout", headers=customer,
                       json={"items": [{"product_id": mine["id"], "quantity": 1}]}).status_code == 404
    assert client.get("/seller/products", headers=h).status_code == 403
    assert all(p["id"] != pid for p in client.get("/pharmacies").json())


def test_old_database_gets_the_new_columns(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/old.db")
    with engine.begin() as c:
        c.execute(text("CREATE TABLE products (id INTEGER PRIMARY KEY, name VARCHAR(200))"))
        c.execute(text("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER)"))
        c.execute(text("INSERT INTO products (name) VALUES ('kept')"))
    added = add_missing_columns(engine)
    assert set(added) == {"products.pharmacy_id", "products.leaflet_text_tr", "orders.pharmacy_id", "orders.commission_rate",
                          "orders.commission_amount", "orders.delivery_fee"}
    assert "pharmacy_id" in {c["name"] for c in inspect(engine).get_columns("products")}
    with engine.connect() as c:
        assert c.execute(text("SELECT name FROM products")).scalar() == "kept"
    assert add_missing_columns(engine) == []  # running again changes nothing


def test_house_pharmacy_rename_and_turkish_leaflets(client):
    from app.core.database import SessionLocal
    from app.data.leaflets import LEAFLETS
    from app.data.leaflets_tr import LEAFLETS_TR
    from app.models import Pharmacy, Product
    from app.services.marketplace import tidy_demo_data
    name = "Panado Paracetamol 500 mg Tablets"
    with SessionLocal() as db:
        house = db.get(Pharmacy, 1)
        house.name, house.licence_number = "E-Pharma Nişantaşı Eczanesi", "34-ECZ-0001"
        db.add(Product(name=name, active_ingredient="Paracetamol", price=Decimal("45"), stock_quantity=5,
                       leaflet_text=LEAFLETS[name], pharmacy_id=1))
        db.add(Product(name=name, active_ingredient="Paracetamol", price=Decimal("46"), stock_quantity=5,
                       leaflet_text="Edited by the admin", pharmacy_id=1))
        db.commit()
        assert tidy_demo_data(db) == 2
        assert db.get(Pharmacy, 1).name == "Mehmet Nişantaşı Eczanesi"
        texts = {p.leaflet_text_tr for p in db.query(Product).filter(Product.name == name)}
        assert texts == {LEAFLETS_TR[name], None}  # an edited English leaflet keeps no stale Turkish text
        assert tidy_demo_data(db) == 0
    assert set(LEAFLETS_TR) == set(LEAFLETS)

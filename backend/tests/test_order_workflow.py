from datetime import date

from tests.conftest import PDF_BYTES


def checkout(client, headers, product_id, qty=1):
    return client.post("/orders/checkout", json={"items": [{"product_id": product_id, "quantity": qty}]},
                       headers=headers)


def upload(client, headers, oid):
    return client.post(f"/orders/{oid}/prescription", headers=headers,
                       files={"file": ("rx.pdf", PDF_BYTES, "application/pdf")})


CARD = {"method": "CARD", "card": {"holder_name": "Test User", "number": "4242 4242 4242 4242",
                                   "expiry_month": 12, "expiry_year": date.today().year + 2, "cvv": "123"}}


def pay(client, headers, oid):
    return client.post(f"/orders/{oid}/pay", json=CARD, headers=headers)


def review(client, headers, oid, approve, note=None):
    return client.post(f"/prescriptions/orders/{oid}/review", json={"approve": approve, "note": note},
                       headers=headers)


def test_non_controlled_order_can_pay_directly(client, customer):
    r = checkout(client, customer, 1, 2)
    assert r.json()["status"] == "READY_FOR_PAYMENT"
    assert r.json()["requires_prescription"] is False
    r = pay(client, customer, r.json()['id'])
    assert r.json()["status"] == "PAID"


def test_controlled_order_is_locked_until_approved(client, customer, pharmacist):
    oid = checkout(client, customer, 2).json()["id"]

    # cannot pay while locked
    assert pay(client, customer, oid).status_code == 409
    assert upload(client, customer, oid).json()["status"] == "PENDING_REVIEW"
    assert pay(client, customer, oid).status_code == 409

    queue = client.get("/prescriptions/queue", headers=pharmacist).json()
    assert [o["id"] for o in queue] == [oid]

    r = review(client, pharmacist, oid, True, "Looks valid")
    assert r.json()["status"] == "APPROVED"
    assert r.json()["prescription"]["status"] == "APPROVED"

    assert pay(client, customer, oid).json()["status"] == "PAID"


def test_rejected_then_reupload(client, customer, pharmacist):
    oid = checkout(client, customer, 2).json()["id"]
    upload(client, customer, oid)
    r = review(client, pharmacist, oid, False, "Signature missing")
    assert r.json()["status"] == "REJECTED"
    assert r.json()["prescription"]["review_note"] == "Signature missing"
    assert pay(client, customer, oid).status_code == 409

    r = upload(client, customer, oid)
    assert r.json()["status"] == "PENDING_REVIEW"
    assert r.json()["prescription"]["status"] == "PENDING_REVIEW"
    assert r.json()["prescription"]["review_note"] is None


def test_reject_requires_note(client, customer, pharmacist):
    oid = checkout(client, customer, 2).json()["id"]
    upload(client, customer, oid)
    assert review(client, pharmacist, oid, False).status_code == 422


def test_pharmacist_cannot_approve_without_file(client, customer, pharmacist):
    oid = checkout(client, customer, 2).json()["id"]
    assert review(client, pharmacist, oid, True).status_code == 409


def test_customer_cannot_approve_own_order(client, customer):
    oid = checkout(client, customer, 2).json()["id"]
    upload(client, customer, oid)
    assert review(client, customer, oid, True).status_code == 403


def test_customer_cannot_touch_someone_elses_order(client, customer, other_customer):
    oid = checkout(client, customer, 2).json()["id"]
    assert client.get(f"/orders/{oid}", headers=other_customer).status_code == 404
    assert upload(client, other_customer, oid).status_code == 404


def test_paying_reduces_stock_and_out_of_stock_blocked(client, customer):
    assert checkout(client, customer, 1, 11).status_code == 409  # only 10 in stock
    oid = checkout(client, customer, 1, 10).json()["id"]
    pay(client, customer, oid)
    p = client.get("/products/1").json()
    assert p["stock_quantity"] == 0


def test_every_transition_is_audited(client, customer, pharmacist, admin):
    oid = checkout(client, customer, 2).json()["id"]
    upload(client, customer, oid)
    review(client, pharmacist, oid, True, "ok")
    pay(client, customer, oid)
    client.post(f"/admin/orders/{oid}/ship", headers=admin)

    logs = client.get("/admin/audit-logs", headers=admin).json()
    actions = [entry["action"] for entry in reversed(logs) if entry["entity"] == "order"]
    assert actions == [
        "CREATED->AWAITING_PRESCRIPTION",
        "AWAITING_PRESCRIPTION->PENDING_REVIEW",
        "PENDING_REVIEW->APPROVED",
        "APPROVED->PAID",
        "PAID->SHIPPED",
    ]

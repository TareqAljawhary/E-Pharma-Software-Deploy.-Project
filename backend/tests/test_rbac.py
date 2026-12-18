import pytest


@pytest.mark.parametrize("method,path", [
    ("get", "/admin/audit-logs"),
    ("get", "/admin/import-requests"),
    ("post", "/admin/pharmacists"),
])
def test_admin_routes_blocked_for_others(client, customer, pharmacist, method, path):
    for headers in (customer, pharmacist):
        r = getattr(client, method)(path, headers=headers, **({"json": {}} if method == "post" else {}))
        assert r.status_code == 403


def test_queue_only_for_pharmacists(client, customer, admin, pharmacist):
    assert client.get("/prescriptions/queue", headers=customer).status_code == 403
    assert client.get("/prescriptions/queue", headers=admin).status_code == 403
    assert client.get("/prescriptions/queue", headers=pharmacist).status_code == 200


def test_checkout_only_for_customers(client, pharmacist):
    r = client.post("/orders/checkout", json={"items": [{"product_id": 1, "quantity": 1}]}, headers=pharmacist)
    assert r.status_code == 403


def test_no_token_is_401(client):
    assert client.get("/orders").status_code == 401


def test_admin_creates_pharmacist_who_can_log_in(client, admin):
    r = client.post("/admin/pharmacists", headers=admin,
                    json={"email": "newph@t.io", "full_name": "New Pharmacist", "password": "Password123"})
    assert r.status_code == 201 and r.json()["role"] == "pharmacist"
    assert client.post("/auth/login", data={"username": "newph@t.io", "password": "Password123"}).status_code == 200

    client.post(f"/admin/pharmacists/{r.json()['id']}/deactivate", headers=admin)
    assert client.post("/auth/login", data={"username": "newph@t.io", "password": "Password123"}).status_code == 403

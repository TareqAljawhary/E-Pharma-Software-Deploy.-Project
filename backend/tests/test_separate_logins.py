"""The customer website and the E-Pharma Panel have separate logins (form field `portal`)."""
import pytest

from app.core.config import Settings, get_settings


def _login(client, email, portal):
    return client.post("/auth/login", data={"username": email, "password": "Password123", "portal": portal})


@pytest.mark.parametrize("email", ["cust@t.io"])
def test_customer_logs_in_on_shop_only(client, email):
    assert _login(client, email, "shop").status_code == 200
    r = _login(client, email, "panel")
    assert r.status_code == 403
    assert "Panel is for pharmacists and admins" in r.json()["detail"]


@pytest.mark.parametrize("email", ["pharma@t.io", "admin@t.io"])
def test_staff_log_in_on_panel_only(client, email):
    r = _login(client, email, "panel")
    assert r.status_code == 200
    assert r.json()["role"] in ("pharmacist", "admin")
    r = _login(client, email, "shop")
    assert r.status_code == 403
    assert "customer website" in r.json()["detail"]


def test_unknown_portal_rejected(client):
    assert _login(client, "cust@t.io", "kitchen").status_code == 422


def test_wrong_password_still_401_on_any_portal(client):
    r = client.post("/auth/login", data={"username": "admin@t.io", "password": "nope", "portal": "shop"})
    assert r.status_code == 401  # does not reveal the account's role


def test_panel_address_allowed_by_cors(client):
    assert "http://localhost:5174" in get_settings().cors_origin_list
    # an older .env that lists only the shop still lets the panel in
    assert "http://localhost:5174" in Settings(cors_origins="http://localhost:5173").cors_origin_list
    r = client.options("/auth/me", headers={"Origin": "http://localhost:5174", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5174"


def test_admin_can_see_but_not_change_pharmacy_products(client, admin):
    products = client.get("/admin/products", headers=admin)
    assert products.status_code == 200 and products.json()
    pid = products.json()[0]["id"]
    assert client.patch(f"/admin/products/{pid}", headers=admin, json={"price": "1.00"}).status_code in (404, 405)
    assert client.post("/admin/products", headers=admin, json={"name": "X", "active_ingredient": "Y", "price": "1.00",
                                                               "stock_quantity": 1}).status_code in (404, 405)
    assert client.delete(f"/admin/products/{pid}/image", headers=admin).status_code in (404, 405)

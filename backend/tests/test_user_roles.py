"""Roles: only an admin can make pharmacists and admins. Public sign-up is always a customer."""
import pytest


def signup(client, **extra):
    body = {"email": "hacker@t.io", "full_name": "Hack Er", "password": "Password123", **extra}
    return client.post("/auth/register", json=body)


@pytest.mark.parametrize("extra", [{"role": "admin"}, {"role": "pharmacist"}, {"is_active": True, "role": "admin"}])
def test_signup_cannot_choose_a_role(client, extra):
    r = signup(client, **extra)
    assert r.status_code == 422  # extra fields are refused


def test_signup_is_always_customer(client):
    assert signup(client).json()["role"] == "customer"


def test_only_admin_manages_users(client, customer, pharmacist):
    for headers in (customer, pharmacist):
        assert client.get("/admin/users", headers=headers).status_code == 403
        assert client.post("/admin/users", headers=headers, json={
            "email": "x@t.io", "full_name": "X Y", "password": "Password123", "role": "admin"}).status_code == 403
        assert client.patch("/admin/users/1", headers=headers, json={"role": "admin"}).status_code == 403


def test_admin_creates_staff_who_can_log_in(client, admin):
    r = client.post("/admin/users", headers=admin, json={
        "email": "boss2@t.io", "full_name": "Second Admin", "password": "Password123", "role": "admin"})
    assert r.status_code == 201 and r.json()["role"] == "admin"
    tok = client.post("/auth/login", data={"username": "boss2@t.io", "password": "Password123"}).json()
    assert client.get("/admin/users", headers={"Authorization": f"Bearer {tok['access_token']}"}).status_code == 200


def test_admin_lists_and_searches_users(client, admin):
    users = client.get("/admin/users", headers=admin).json()
    assert {"customer", "pharmacist", "admin"} <= {u["role"] for u in users}
    assert all("password_hash" not in u for u in users)
    only = client.get("/admin/users?role=customer", headers=admin).json()
    assert only and all(u["role"] == "customer" for u in only)
    assert [u["email"] for u in client.get("/admin/users?q=CUST", headers=admin).json()] == ["cust@t.io"]


def _id(client, admin, email):
    return next(u["id"] for u in client.get("/admin/users", headers=admin).json() if u["email"] == email)


def test_promote_customer_takes_effect_at_once(client, admin, customer):
    uid = _id(client, admin, "cust@t.io")
    r = client.patch(f"/admin/users/{uid}", headers=admin, json={"role": "pharmacist"})
    assert r.status_code == 200 and r.json()["role"] == "pharmacist"
    # the same login token now has pharmacist rights (role is read from the database)...
    assert client.get("/seller/me", headers=customer).status_code == 200
    # ...but a pharmacist can't work until their own pharmacy is verified by an admin
    r = client.get("/prescriptions/queue", headers=customer)
    assert r.status_code == 403 and "Register your pharmacy" in r.json()["detail"]
    logs = client.get("/admin/audit-logs", headers=admin).json()
    assert any(l["action"] == "user.updated" and "customer -> pharmacist" in (l["detail"] or "") for l in logs)


def test_admin_cannot_demote_or_deactivate_self(client, admin):
    me = client.get("/auth/me", headers=admin).json()["id"]
    assert client.patch(f"/admin/users/{me}", headers=admin, json={"role": "customer"}).status_code == 400
    assert client.patch(f"/admin/users/{me}", headers=admin, json={"is_active": False}).status_code == 400


def test_always_one_active_admin(client, admin):
    # make a second admin, then that admin demotes the first; the last one can't be removed
    client.post("/admin/users", headers=admin, json={
        "email": "boss2@t.io", "full_name": "Second Admin", "password": "Password123", "role": "admin"})
    tok = client.post("/auth/login", data={"username": "boss2@t.io", "password": "Password123"}).json()["access_token"]
    boss2 = {"Authorization": f"Bearer {tok}"}
    first = client.get("/auth/me", headers=admin).json()["id"]
    assert client.patch(f"/admin/users/{first}", headers=boss2, json={"role": "customer"}).status_code == 200
    second = client.get("/auth/me", headers=boss2).json()["id"]
    assert client.patch(f"/admin/users/{second}", headers=boss2, json={"role": "customer"}).status_code == 400


def test_deactivated_user_cannot_log_in(client, admin):
    uid = _id(client, admin, "cust@t.io")
    client.patch(f"/admin/users/{uid}", headers=admin, json={"is_active": False})
    assert client.post("/auth/login", data={"username": "cust@t.io", "password": "Password123"}).status_code == 403
    client.patch(f"/admin/users/{uid}", headers=admin, json={"is_active": True})
    assert client.post("/auth/login", data={"username": "cust@t.io", "password": "Password123"}).status_code == 200


def test_demo_style_test_emails_are_accepted(client, admin):
    r = client.post("/admin/users", headers=admin, json={
        "email": "new.pharmacist@epharma.test", "full_name": "New Ph", "password": "Password123", "role": "pharmacist"})
    assert r.status_code == 201
    assert client.post("/auth/register", json={"email": "a@b.localhost", "full_name": "A B",
                                               "password": "Password123"}).status_code == 422

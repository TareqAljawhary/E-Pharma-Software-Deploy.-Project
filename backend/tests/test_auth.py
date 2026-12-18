from app.core.security import hash_password, verify_password


def test_password_is_hashed():
    h = hash_password("Password123")
    assert h != "Password123"
    assert verify_password("Password123", h)
    assert not verify_password("wrong", h)


def test_register_creates_customer_and_login_works(client):
    r = client.post("/auth/register", json={"email": "New@Example.com", "full_name": "New User",
                                            "password": "Password123"})
    assert r.status_code == 201
    assert r.json()["role"] == "customer"
    assert r.json()["email"] == "new@example.com"

    r = client.post("/auth/login", data={"username": "new@example.com", "password": "Password123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == "new@example.com"


def test_duplicate_email_rejected(client):
    body = {"email": "cust@t.io", "full_name": "Dup", "password": "Password123"}
    assert client.post("/auth/register", json=body).status_code == 409


def test_wrong_password(client):
    r = client.post("/auth/login", data={"username": "cust@t.io", "password": "nope"})
    assert r.status_code == 401


def test_invalid_token(client):
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


# ---- account: keep me logged in, edit name, change password ----
import jwt  # noqa: E402

from app.core.config import get_settings  # noqa: E402


def _login(client, password="Password123", remember=None):
    data = {"username": "cust@t.io", "password": password}
    if remember is not None:
        data["remember"] = remember
    return client.post("/auth/login", data=data)


def _lifetime_hours(token):
    p = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"], options={"verify_exp": False})
    import time
    return (p["exp"] - time.time()) / 3600


def test_keep_me_logged_in_gives_longer_login(client):
    short = _lifetime_hours(_login(client).json()["access_token"])
    long = _lifetime_hours(_login(client, remember="true").json()["access_token"])
    assert short <= 1.01 and long > 24 * 6


def test_login_ignores_email_case_and_spaces(client):
    r = client.post("/auth/login", data={"username": "  CUST@t.io ", "password": "Password123"})
    assert r.status_code == 200


def test_edit_my_name(client, customer):
    r = client.patch("/auth/me", headers=customer, json={"full_name": "  Ayşe   Yılmaz "})
    assert r.status_code == 200 and r.json()["full_name"] == "Ayşe Yılmaz"
    assert client.get("/auth/me", headers=customer).json()["full_name"] == "Ayşe Yılmaz"
    assert client.patch("/auth/me", headers=customer, json={"full_name": "  "}).status_code == 422


def test_change_password(client, customer):
    bad = client.post("/auth/change-password", headers=customer,
                      json={"current_password": "wrong", "new_password": "NewPassword1"})
    assert bad.status_code == 400
    ok = client.post("/auth/change-password", headers=customer,
                     json={"current_password": "Password123", "new_password": "NewPassword1"})
    assert ok.status_code == 204
    assert _login(client).status_code == 401
    assert _login(client, password="NewPassword1").status_code == 200


def test_account_needs_login(client):
    assert client.patch("/auth/me", json={"full_name": "X Y"}).status_code == 401

"""/auth/me must work for the demo accounts from seed.py (they use the reserved .test domain)."""

def test_me_works_for_seed_style_test_domain(client):
    from app.core.database import SessionLocal
    from app.core.security import hash_password
    from app.models import Role, User

    db = SessionLocal()
    db.add(User(email="demo@epharma.test", full_name="Demo", password_hash=hash_password("Password123"),
                role=Role.CUSTOMER))
    db.commit()
    db.close()
    token = client.post("/auth/login", data={"username": "demo@epharma.test", "password": "Password123"}).json()
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token['access_token']}"})
    assert r.status_code == 200
    assert r.json()["email"] == "demo@epharma.test"

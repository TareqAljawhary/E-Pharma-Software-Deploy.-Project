import os
import tempfile

# Point the app at a throwaway database and upload folder BEFORE importing it.
_tmp = tempfile.mkdtemp(prefix="epharma-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["PRODUCT_IMAGE_DIR"] = f"{_tmp}/product-images"
os.environ["DOCUMENT_DIR"] = f"{_tmp}/pharmacy-documents"
os.environ["JWT_SECRET"] = "test-secret-key-that-is-long-enough-for-hs256"
# Tests must never call the real AI (costs money, needs internet), even if .env has a key.
os.environ["LLM_API_KEY"] = ""

from decimal import Decimal  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Product, Role, User  # noqa: E402

PDF_BYTES = b"%PDF-1.4\n%fake test prescription\n"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    for email, role in [("admin@t.io", Role.ADMIN), ("pharma@t.io", Role.PHARMACIST),
                        ("cust@t.io", Role.CUSTOMER), ("other@t.io", Role.CUSTOMER)]:
        db.add(User(email=email, full_name=email.split("@")[0], password_hash=hash_password("Password123"),
                    role=role))
    db.add_all([
        Product(name="Paracetamol", active_ingredient="Paracetamol", price=Decimal("10.00"),
                stock_quantity=10, is_controlled=False, leaflet_text="Take 1 tablet every 6 hours."),
        Product(name="Controlled Med", active_ingredient="Something", price=Decimal("50.00"),
                stock_quantity=5, is_controlled=True, leaflet_text="Prescription only."),
    ])
    db.commit()
    db.close()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def login(client: TestClient, email: str) -> dict[str, str]:
    r = client.post("/auth/login", data={"username": email, "password": "Password123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def customer(client):
    return login(client, "cust@t.io")


@pytest.fixture
def other_customer(client):
    return login(client, "other@t.io")


@pytest.fixture
def pharmacist(client):
    return login(client, "pharma@t.io")


@pytest.fixture
def admin(client):
    return login(client, "admin@t.io")

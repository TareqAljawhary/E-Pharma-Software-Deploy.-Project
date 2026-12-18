from tests.conftest import PDF_BYTES, PNG_BYTES


def _locked_order(client, customer):
    r = client.post("/orders/checkout", json={"items": [{"product_id": 2, "quantity": 1}]}, headers=customer)
    assert r.json()["status"] == "AWAITING_PRESCRIPTION"
    return r.json()["id"]


def _upload(client, headers, order_id, name, data, content_type):
    return client.post(f"/orders/{order_id}/prescription", headers=headers,
                       files={"file": (name, data, content_type)})


def test_accepts_pdf(client, customer):
    oid = _locked_order(client, customer)
    r = _upload(client, customer, oid, "rx.pdf", PDF_BYTES, "application/pdf")
    assert r.status_code == 200
    assert r.json()["prescription"]["mime_type"] == "application/pdf"


def test_accepts_png(client, customer):
    oid = _locked_order(client, customer)
    assert _upload(client, customer, oid, "rx.png", PNG_BYTES, "image/png").status_code == 200


def test_rejects_file_over_5mb(client, customer):
    oid = _locked_order(client, customer)
    big = b"%PDF-" + b"0" * (5 * 1024 * 1024)
    assert _upload(client, customer, oid, "big.pdf", big, "application/pdf").status_code == 413


def test_rejects_renamed_executable(client, customer):
    """The browser says PDF, but the bytes are a Windows .exe: must be rejected."""
    oid = _locked_order(client, customer)
    exe = b"MZ\x90\x00" + b"\x00" * 100
    assert _upload(client, customer, oid, "rx.pdf", exe, "application/pdf").status_code == 415


def test_rejects_jpeg(client, customer):
    oid = _locked_order(client, customer)
    jpeg = b"\xff\xd8\xff\xe0" + b"\x00" * 100
    assert _upload(client, customer, oid, "rx.jpg", jpeg, "image/jpeg").status_code == 415


def test_rejects_empty_file(client, customer):
    oid = _locked_order(client, customer)
    assert _upload(client, customer, oid, "rx.pdf", b"", "application/pdf").status_code == 415


def test_stored_under_random_name(client, customer, pharmacist):
    oid = _locked_order(client, customer)
    pid = _upload(client, customer, oid, "my-name.pdf", PDF_BYTES, "application/pdf").json()["prescription"]["id"]
    r = client.get(f"/prescriptions/{pid}/file", headers=pharmacist)
    assert r.status_code == 200
    assert r.content == PDF_BYTES
    assert "my-name" not in r.headers.get("content-disposition", "")

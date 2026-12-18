def test_search_by_name_and_ingredient(client):
    assert [p["name"] for p in client.get("/products", params={"q": "para"}).json()] == ["Paracetamol"]
    assert len(client.get("/products", params={"controlled": True}).json()) == 1


def test_product_detail_has_leaflet(client):
    assert "tablet" in client.get("/products/1").json()["leaflet_text"]


def test_import_request_flow(client, customer, other_customer, admin):
    r = client.post("/import-requests", headers=customer,
                    json={"medicine_name": "Rare Med", "country_of_origin": "Germany", "quantity": 2})
    assert r.status_code == 201 and r.json()["status"] == "SUBMITTED"
    rid = r.json()["id"]

    assert client.get(f"/import-requests/{rid}", headers=other_customer).status_code == 404

    r = client.patch(f"/admin/import-requests/{rid}", headers=admin,
                     json={"status": "IN_PROGRESS", "admin_note": "Sent to supplier"})
    assert r.json()["status"] == "IN_PROGRESS"
    assert client.get(f"/import-requests/{rid}", headers=customer).json()["admin_note"] == "Sent to supplier"


def test_assistant_answers_with_disclaimer(client, customer):
    r = client.post("/assistant/ask", headers=customer, json={"product_id": 1, "question": "How often?"})
    assert r.status_code == 200
    assert r.json()["disclaimer"]
    assert r.json()["is_emergency"] is False


def test_assistant_emergency_response(client, customer):
    r = client.post("/assistant/ask", headers=customer,
                    json={"product_id": 1, "question": "I think I took an overdose"})
    assert r.json()["is_emergency"] is True
    assert "112" in r.json()["answer"]

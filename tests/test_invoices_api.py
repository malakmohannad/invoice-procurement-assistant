from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def test_list_invoices_returns_stored_rows():
    response = client.get("/invoices")
    assert response.status_code == 200
    rows = response.json()
    assert isinstance(rows, list)
    assert len(rows) >= 1
    first = rows[0]
    assert set(first.keys()) >= {"id", "file_name", "needs_review", "flags", "seller_name", "total"}

def test_get_one_invoice_returns_its_data():
    listed = client.get("/invoices").json()
    invoice_id = listed[0]["id"]
    response = client.get(f"/invoices/{invoice_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == invoice_id
    assert "items" in body

def test_get_missing_invoice_is_404():
    assert client.get("/invoices/999999").status_code == 404

def test_cors_allows_the_react_dev_server():
    response = client.options(
        "/invoices",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
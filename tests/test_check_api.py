from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

import app.main as main
from app.db import Base, InvoiceRecord, VendorRecord, engine, save_invoice
from app.policy.vendors import add_vendor
from app.schemas.invoice import Invoice
from app.validate.validator import validate_invoice

def make_invoice(seller="Mclean Inc", total="500", item_total="500") -> Invoice:
    return Invoice(
        invoice={
            "client_name": "A", "client_address": "B", "seller_name": seller,
            "seller_address": "D", "invoice_number": "1", "invoice_date": "01/01/2026",
        },
        items=[{"description": "x", "quantity": "1", "total_price": item_total}],
        subtotal={"tax": "0", "total": total},
    )

def clean():
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.execute(delete(VendorRecord))
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("check-api-%")))
        s.commit()

def test_check_endpoint_returns_decision_and_citations():
    clean()
    try:
        add_vendor("Mclean Inc")
        invoice = validate_invoice(make_invoice())
        new_id = save_invoice("check-api-1.jpg", invoice)

        client = TestClient(main.app)
        response = client.post(f"/invoices/{new_id}/check")

        assert response.status_code == 200
        body = response.json()
        assert body["decision"] == "approve"
        assert body["approver"] == "AP staff"
        assert body["approval_section"] == "AP-1.2"
    finally:
        clean()

def test_check_endpoint_reviews_unknown_vendor():
    clean()
    try:
        invoice = validate_invoice(make_invoice(seller="Nobody Ltd"))
        new_id = save_invoice("check-api-2.jpg", invoice)

        client = TestClient(main.app)
        body = client.post(f"/invoices/{new_id}/check").json()

        assert body["decision"] == "review"
        assert "VR-1.1" in {f["section"] for f in body["findings"]}
    finally:
        clean()

def test_check_endpoint_unknown_id_is_404():
    client = TestClient(main.app)
    response = client.post("/invoices/999999999/check")
    assert response.status_code == 404
from pathlib import Path

from fastapi.testclient import TestClient

import app.main as main
from app.config import settings
from app.schemas.invoice import Invoice

SAMPLE = Path(settings.images_dir) / "batch1_1" / "batch1-0360.jpg"

def test_extract_endpoint_returns_validated_invoice(monkeypatch):
    seen = {}

    def fake_extract(text):
        seen["text"] = text
        invoice = Invoice.model_validate(
            {
                "invoice": {
                    "client_name": "Richards and Sons",
                    "client_address": "094 Mcintosh Estates Suite 179 East Sherry, TX 54155",
                    "seller_name": "Mclean Inc",
                    "seller_address": "245 Robert Viaduct Patriciaberg, TN 36261",
                    "invoice_number": "58126171",
                    "invoice_date": "08/14/2015",
                },
                "items": [{"description": "x", "quantity": "5,00", "total_price": "9 631,87"}],
                "subtotal": {"tax": "3 088,43", "total": "33 972,73"},
            }
        )
        return invoice, None

    monkeypatch.setattr(main, "extract_invoice", fake_extract)

    client = TestClient(main.app)
    with open(SAMPLE, "rb") as f:
        response = client.post("/extract", files={"file": ("batch1-0360.jpg", f, "image/jpeg")})

    assert response.status_code == 200
    assert "58126171" in seen["text"]
    body = response.json()
    assert body["invoice"]["invoice_number"] == "58126171"
    assert body["needs_review"] is True

    assert isinstance(body["id"], int)

    from sqlalchemy.orm import Session
    from app.db import InvoiceRecord, engine

    with Session(engine) as session:
        record = session.get(InvoiceRecord, body["id"])
        assert record.file_name == "batch1-0360.jpg"
        assert record.needs_review is True
        session.delete(record)
        session.commit()
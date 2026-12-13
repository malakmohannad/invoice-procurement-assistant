from app.db import InvoiceRecord, init_db, save_invoice
from app.db import engine
from sqlalchemy.orm import Session

from app.schemas.invoice import Invoice

def make_invoice() -> Invoice:
    return Invoice.model_validate(
        {
            "invoice": {
                "client_name": "Richards and Sons",
                "client_address": "094 Mcintosh Estates Suite 179 East Sherry, TX 54155",
                "seller_name": "Mclean Inc",
                "seller_address": "245 Robert Viaduct Patriciaberg, TN 36261",
                "invoice_number": "TEST-0001",
                "invoice_date": "08/14/2015",
            },
            "items": [{"description": "x", "quantity": "1,00", "total_price": "10,00"}],
            "subtotal": {"tax": "1,00", "total": "11,00"},
            "needs_review": True,
            "flags": ["total_does_not_match_items"],
        }
    )

def test_save_invoice_roundtrip():
    init_db()
    record_id = save_invoice("test.jpg", make_invoice())

    with Session(engine) as session:
        record = session.get(InvoiceRecord, record_id)
        assert record.file_name == "test.jpg"
        assert record.needs_review is True
        assert record.flags == ["total_does_not_match_items"]
        assert record.data["invoice"]["invoice_number"] == "TEST-0001"
        session.delete(record)
        session.commit()
import pytest
from sqlalchemy import delete

from app.db import Base, VendorRecord, engine
from app.policy.vendors import add_vendor, check_vendor
from app.schemas.invoice import Invoice

def make_invoice(seller: str) -> Invoice:
    return Invoice(
        invoice={
            "client_name": "A", "client_address": "B", "seller_name": seller,
            "seller_address": "D", "invoice_number": "1", "invoice_date": "01/01/2026",
        },
        subtotal={"tax": "0", "total": "100"},
    )

@pytest.fixture(autouse=True)
def clean_vendors():
    Base.metadata.create_all(engine)
    from sqlalchemy.orm import Session
    with Session(engine) as s:
        s.execute(delete(VendorRecord))
        s.commit()
    yield
    with Session(engine) as s:
        s.execute(delete(VendorRecord))
        s.commit()

def test_active_vendor_is_ok_even_with_different_case_and_punctuation():
    add_vendor("Mclean Inc", status="active")
    result = check_vendor(make_invoice("MCLEAN INC."))
    assert result["verdict"] == "ok"

def test_unknown_vendor_goes_to_review():
    result = check_vendor(make_invoice("Nobody Ltd"))
    assert result["verdict"] == "review"
    assert result["section"] == "VR-1.1"

def test_on_hold_vendor_goes_to_review():
    add_vendor("Held Co", status="on_hold")
    result = check_vendor(make_invoice("Held Co"))
    assert result["verdict"] == "review"
    assert result["section"] == "VR-1.2"

def test_blocked_vendor_is_rejected():
    add_vendor("Bad Co", status="blocked")
    result = check_vendor(make_invoice("Bad Co"))
    assert result["verdict"] == "reject"
    assert result["section"] == "VR-1.2"
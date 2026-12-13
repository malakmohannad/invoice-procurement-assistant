import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db import Base, InvoiceRecord, VendorRecord, engine, save_invoice
from app.policy.check import check_invoice_policy
from app.policy.vendors import add_vendor
from app.schemas.invoice import Invoice
from app.validate.validator import validate_invoice

def make_invoice(seller: str, total: str, item_total: str) -> Invoice:
    return Invoice(
        invoice={
            "client_name": "A", "client_address": "B", "seller_name": seller,
            "seller_address": "D", "invoice_number": "1", "invoice_date": "01/01/2026",
        },
        items=[{"description": "x", "quantity": "1", "total_price": item_total}],
        subtotal={"tax": "0", "total": total},
    )

@pytest.fixture(autouse=True)
def clean_vendors():
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.execute(delete(VendorRecord))
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("check-test-%")))
        s.commit()
    yield
    with Session(engine) as s:
        s.execute(delete(VendorRecord))
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("check-test-%")))
        s.commit()

def sections(result):
    return {f["section"] for f in result["findings"]}

def test_clean_invoice_from_active_vendor_is_approved():
    add_vendor("Mclean Inc")
    invoice = validate_invoice(make_invoice("Mclean Inc", "33972.73", "33972.73"))
    result = check_invoice_policy(invoice)
    assert result["decision"] == "approve"
    assert result["approver"] == "finance director"
    assert result["approval_section"] == "AP-1.2"

def test_mismatched_total_goes_to_review_with_citations():
    add_vendor("Mclean Inc")
    invoice = validate_invoice(make_invoice("Mclean Inc", "500", "100"))
    result = check_invoice_policy(invoice)
    assert result["decision"] == "review"
    assert {"VT-1.3", "AP-1.4"} <= sections(result)

def test_unknown_vendor_goes_to_review():
    invoice = validate_invoice(make_invoice("Nobody Ltd", "100", "100"))
    result = check_invoice_policy(invoice)
    assert result["decision"] == "review"
    assert "VR-1.1" in sections(result)

def test_blocked_vendor_is_rejected_even_when_invoice_is_flagged():
    add_vendor("Bad Co", status="blocked")
    invoice = validate_invoice(make_invoice("Bad Co", "500", "100"))
    result = check_invoice_policy(invoice)
    assert result["decision"] == "reject"
    assert "VR-1.2" in sections(result)

def test_unreadable_total_has_no_approver():
    add_vendor("Mclean Inc")
    invoice = validate_invoice(make_invoice("Mclean Inc", "n/a", "100"))
    result = check_invoice_policy(invoice)
    assert result["decision"] == "review"
    assert result["approver"] is None
    assert "RF-1.4" in sections(result)

def test_duplicate_invoice_is_rejected_with_citation():
    add_vendor("Mclean Inc")
    first = validate_invoice(make_invoice("Mclean Inc", "100", "100"))
    save_invoice("check-test-1.jpg", first)
    second = validate_invoice(make_invoice("Mclean Inc", "100", "100"))
    result = check_invoice_policy(second)
    assert result["decision"] == "reject"
    assert "DU-1.2" in sections(result)

def test_stored_invoice_is_not_a_duplicate_of_itself():
    add_vendor("Mclean Inc")
    invoice = validate_invoice(make_invoice("Mclean Inc", "100", "100"))
    new_id = save_invoice("check-test-2.jpg", invoice)
    result = check_invoice_policy(invoice, exclude_id=new_id)
    assert result["decision"] == "approve"
    assert "DU-1.2" not in sections(result)
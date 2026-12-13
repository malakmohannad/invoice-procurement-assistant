import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db import Base, InvoiceRecord, engine, save_invoice
from app.policy.duplicates import check_duplicates
from app.schemas.invoice import Invoice

def make_invoice(seller="Mclean Inc", number="100", total="500", date="01/02/2026") -> Invoice:
    return Invoice(
        invoice={
            "client_name": "A", "client_address": "B", "seller_name": seller,
            "seller_address": "D", "invoice_number": number, "invoice_date": date,
        },
        subtotal={"tax": "0", "total": total},
    )

@pytest.fixture(autouse=True)
def clean_invoices():
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("dup-test-%")))
        s.commit()
    yield
    with Session(engine) as s:
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("dup-test-%")))
        s.commit()

def test_no_earlier_invoice_means_no_findings():
    assert check_duplicates(make_invoice(seller="Unique Seller Zzz")) == []

def test_same_vendor_and_number_is_rejected():
    save_invoice("dup-test-1.jpg", make_invoice())
    findings = check_duplicates(make_invoice())
    assert [f["section"] for f in findings] == ["DU-1.2"]
    assert findings[0]["verdict"] == "reject"

def test_same_vendor_total_and_date_with_new_number_goes_to_review():
    save_invoice("dup-test-2.jpg", make_invoice(number="100"))
    findings = check_duplicates(make_invoice(number="101"))
    assert [f["section"] for f in findings] == ["DU-1.3"]
    assert findings[0]["verdict"] == "review"

def test_different_vendor_is_not_a_duplicate():
    save_invoice("dup-test-3.jpg", make_invoice(seller="Other Co"))
    assert check_duplicates(make_invoice(seller="Mclean Inc")) == []

def test_the_invoice_itself_is_skipped():
    new_id = save_invoice("dup-test-4.jpg", make_invoice())
    assert check_duplicates(make_invoice(), exclude_id=new_id) == []
from decimal import Decimal

import pytest

from app.policy.approval import approval_level, invoice_approval_level
from app.schemas.invoice import Invoice

CASES = [
    ("500", "AP staff"),
    ("1000", "AP staff"),
    ("1000.01", "department approver"),
    ("10000", "department approver"),
    ("10000.01", "finance manager"),
    ("25000", "finance manager"),
    ("25000.01", "finance director"),
    ("33972.73", "finance director"),
]

@pytest.mark.parametrize("total,approver", CASES)
def test_approval_level_boundaries(total, approver):
    result = approval_level(Decimal(total))
    assert result["approver"] == approver
    assert result["section"] == "AP-1.2"

def make_invoice(total: str) -> Invoice:
    return Invoice(
        invoice={
            "client_name": "A", "client_address": "B", "seller_name": "C",
            "seller_address": "D", "invoice_number": "1", "invoice_date": "01/01/2026",
        },
        subtotal={"tax": "0", "total": total},
    )

def test_invoice_total_in_european_format():
    result = invoice_approval_level(make_invoice("33 972,73"))
    assert result["approver"] == "finance director"

def test_unreadable_total_gives_no_level():
    assert invoice_approval_level(make_invoice("n/a")) is None
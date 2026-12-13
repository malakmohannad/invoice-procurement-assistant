from app.schemas.invoice import Invoice
from app.validate.validator import validate_invoice

def make_invoice(item_prices, total, tax="0,00"):
    return Invoice.model_validate({
        "invoice": {
            "invoice_number": "1",
            "invoice_date": "01/02/2021",
            "client_name": "A",
            "client_address": "x",
            "seller_name": "B",
            "seller_address": "y",
        },
        "items": [
            {"description": "d", "quantity": "1", "total_price": p} for p in item_prices
        ],
        "subtotal": {"tax": tax, "total": total},
    })

def test_total_equal_to_items_sum_is_not_flagged():
    inv = validate_invoice(make_invoice(["100,00", "295,96"], "395,96", tax="36,00"))
    assert inv.needs_review is False
    assert inv.flags == []

def test_total_equal_to_items_plus_tax_is_not_flagged():
    inv = validate_invoice(make_invoice(["100,00", "200,00"], "330,00", tax="30,00"))
    assert inv.needs_review is False
    assert inv.flags == []

def test_small_rounding_gap_is_not_flagged():
    inv = validate_invoice(make_invoice(["100,00", "295,98"], "395,96", tax="36,00"))
    assert inv.needs_review is False

def test_wrong_total_is_flagged():
    inv = validate_invoice(make_invoice(["100,00", "295,96"], "400,00", tax="36,00"))
    assert inv.needs_review is True
    assert "total_does_not_match_items" in inv.flags

def test_unreadable_amount_is_flagged():
    inv = validate_invoice(make_invoice(["abc"], "10,00"))
    assert inv.needs_review is True
    assert "amount_not_readable" in inv.flags
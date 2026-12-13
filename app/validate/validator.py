from decimal import Decimal

from app.data.normalize import money_equal, parse_money
from app.schemas.invoice import Invoice

ROUNDING_TOLERANCE = Decimal("0.05")

def validate_invoice(invoice: Invoice) -> Invoice:
    flags = []

    try:
        items_sum = sum(parse_money(item.total_price) for item in invoice.items)
        tax = parse_money(invoice.subtotal.tax)
        total = parse_money(invoice.subtotal.total)

        total_is_items_sum = abs(items_sum - total) <= ROUNDING_TOLERANCE
        total_is_items_plus_tax = abs(items_sum + tax - total) <= ROUNDING_TOLERANCE
        if not (total_is_items_sum or total_is_items_plus_tax):
            flags.append("total_does_not_match_items")
    except (ValueError, TypeError, ArithmeticError):
        flags.append("amount_not_readable")

    invoice.flags = flags
    invoice.needs_review = len(flags) > 0
    return invoice
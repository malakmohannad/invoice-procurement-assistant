from decimal import Decimal

from app.schemas.invoice import Invoice

# (upper limit in USD, approver). Limits are the ones in policy AP-1.2.
LEVELS = [
    (Decimal("1000"), "AP staff"),
    (Decimal("10000"), "department approver"),
    (Decimal("25000"), "finance manager"),
]
TOP_APPROVER = "finance director"
SECTION = "AP-1.2"

def approval_level(total: Decimal) -> dict:
    for limit, approver in LEVELS:
        if total <= limit:
            return {"approver": approver, "section": SECTION}
    return {"approver": TOP_APPROVER, "section": SECTION}

def invoice_approval_level(invoice: Invoice) -> dict | None:
    total = invoice.subtotal.total_amount()
    if total is None:
        return None
    return approval_level(total)

ORDER = [name for _, name in LEVELS] + [TOP_APPROVER]

def level_at_least(actual: str, required: str) -> bool:
    if required not in ORDER:
        return True
    if actual not in ORDER:
        return False
    return ORDER.index(actual) >= ORDER.index(required)
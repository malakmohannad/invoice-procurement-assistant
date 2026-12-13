from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.normalize import money_equal, norm_str, parse_date
from app.db import InvoiceRecord, engine
from app.schemas.invoice import Invoice

def check_duplicates(invoice: Invoice, exclude_id: int | None = None) -> list[dict]:
    seller = norm_str(invoice.invoice.seller_name)
    number = norm_str(invoice.invoice.invoice_number)
    total = invoice.subtotal.total
    date = invoice.invoice.invoice_date

    findings = []
    with Session(engine) as session:
        records = session.scalars(select(InvoiceRecord)).all()

    for record in records:
        if record.id == exclude_id:
            continue
        other = Invoice.model_validate(record.data)
        if norm_str(other.invoice.seller_name) != seller:
            continue
        if norm_str(other.invoice.invoice_number) == number:
            findings.append({
                "verdict": "reject",
                "section": "DU-1.2",
                "reason": f"duplicate of stored invoice {record.id} (same vendor and invoice number)",
            })
        elif (
            parse_date(date) is not None
            and money_equal(other.subtotal.total, total)
            and parse_date(other.invoice.invoice_date) == parse_date(date)
        ):
            findings.append({
                "verdict": "review",
                "section": "DU-1.3",
                "reason": f"possible duplicate of stored invoice {record.id} (same vendor, total and date)",
            })
    return findings
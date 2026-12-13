from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.normalize import norm_str
from app.db import VendorRecord, engine
from app.schemas.invoice import Invoice

def add_vendor(name: str, address: str = "", tax_id: str = "", iban: str = "", status: str = "active") -> int:
    with Session(engine) as session:
        vendor = VendorRecord(
            name=name, name_key=norm_str(name), address=address,
            tax_id=tax_id, iban=iban, status=status,
        )
        session.add(vendor)
        session.commit()
        return vendor.id

def find_vendor(name: str) -> VendorRecord | None:
    with Session(engine) as session:
        return session.scalar(select(VendorRecord).where(VendorRecord.name_key == norm_str(name)))

def check_vendor(invoice: Invoice) -> dict:
    vendor = find_vendor(invoice.invoice.seller_name)
    if vendor is None:
        return {"verdict": "review", "section": "VR-1.1", "reason": "seller is not in the approved vendor table"}
    if vendor.status == "blocked":
        return {"verdict": "reject", "section": "VR-1.2", "reason": "vendor is blocked"}
    if vendor.status == "on_hold":
        return {"verdict": "review", "section": "VR-1.2", "reason": "vendor is on hold"}
    return {"verdict": "ok", "section": "VR-1.1", "reason": "vendor is active"}
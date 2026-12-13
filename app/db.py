from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import settings
from app.schemas.invoice import Invoice

def _driver_url(url: str) -> str:
    return url.replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(_driver_url(settings.database_url))

class Base(DeclarativeBase):
    pass

class InvoiceRecord(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    file_name: Mapped[str] = mapped_column(String)
    data: Mapped[dict] = mapped_column(JSON)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    flags: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

class VendorRecord(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String)
    name_key: Mapped[str] = mapped_column(String, unique=True)
    address: Mapped[str] = mapped_column(String, default="")
    tax_id: Mapped[str] = mapped_column(String, default="")
    iban: Mapped[str] = mapped_column(String, default="")
    status: Mapped[str] = mapped_column(String, default="active")

class ApprovalRecord(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String, default="pending")
    policy_decision: Mapped[str] = mapped_column(String)
    required_approver: Mapped[str] = mapped_column(String, default="")
    requested_by: Mapped[str] = mapped_column(String)
    decided_by: Mapped[str] = mapped_column(String, default="")
    comment: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class AuditRecord(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    invoice_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

def init_db() -> None:
    Base.metadata.create_all(engine)

def save_invoice(file_name: str, invoice: Invoice) -> int:
    with Session(engine) as session:
        record = InvoiceRecord(
            file_name=file_name,
            data=invoice.model_dump(),
            needs_review=invoice.needs_review,
            flags=list(invoice.flags),
        )
        session.add(record)
        session.commit()
        return record.id

def get_invoice(invoice_id: int) -> Invoice | None:
    with Session(engine) as session:
        record = session.get(InvoiceRecord, invoice_id)
        if record is None:
            return None
        return Invoice.model_validate(record.data)

def list_invoices() -> list[dict]:
    with Session(engine) as session:
        records = session.query(InvoiceRecord).order_by(InvoiceRecord.id).all()
        rows = []
        for record in records:
            data = record.data or {}
            invoice = data.get("invoice") or {}
            subtotal = data.get("subtotal") or {}
            rows.append({
                "id": record.id,
                "file_name": record.file_name,
                "needs_review": record.needs_review,
                "flags": list(record.flags or []),
                "seller_name": invoice.get("seller_name"),
                "total": subtotal.get("total"),
            })
        return rows

def list_approvals() -> list[dict]:
    with Session(engine) as session:
        records = session.query(ApprovalRecord).order_by(ApprovalRecord.id).all()
        return [
            {
                "id": record.id,
                "invoice_id": record.invoice_id,
                "status": record.status,
                "policy_decision": record.policy_decision,
                "required_approver": record.required_approver,
                "requested_by": record.requested_by,
                "decided_by": record.decided_by,
                "comment": record.comment,
            }
            for record in records
        ]
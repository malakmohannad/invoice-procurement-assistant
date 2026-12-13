import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import ApprovalRecord, AuditRecord, Base, InvoiceRecord, VendorRecord, engine, save_invoice
from app.policy.vendors import add_vendor
from app.schemas.invoice import Invoice
from app.validate.validator import validate_invoice
from workflow.approvals import WorkflowError, decide, request_approval

def make_invoice(seller="Mclean Inc", number="1") -> Invoice:
    return Invoice(
        invoice={
            "client_name": "A", "client_address": "B", "seller_name": seller,
            "seller_address": "D", "invoice_number": number, "invoice_date": "01/01/2026",
        },
        items=[{"description": "x", "quantity": "1", "total_price": "500"}],
        subtotal={"tax": "0", "total": "500"},
    )

def wipe():
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.execute(delete(ApprovalRecord))
        s.execute(delete(AuditRecord).where(AuditRecord.actor.like("wf-%")))
        s.execute(delete(VendorRecord))
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("wf-test-%")))
        s.commit()

@pytest.fixture(autouse=True)
def clean():
    wipe()
    yield
    wipe()

def audit_actions(actor):
    with Session(engine) as s:
        rows = s.scalars(select(AuditRecord).where(AuditRecord.actor == actor).order_by(AuditRecord.id)).all()
        return [r.action for r in rows]

def stored_invoice(seller="Mclean Inc", number="1") -> int:
    return save_invoice("wf-test-1.jpg", validate_invoice(make_invoice(seller, number)))

def test_request_stores_policy_decision_and_writes_audit():
    add_vendor("Mclean Inc")
    approval_id = request_approval(stored_invoice(), "wf-ap")
    with Session(engine) as s:
        approval = s.get(ApprovalRecord, approval_id)
        assert approval.status == "pending"
        assert approval.policy_decision == "approve"
        assert approval.required_approver == "AP staff"
    assert audit_actions("wf-ap") == ["request_approval"]

def test_approver_can_approve_and_it_is_audited():
    add_vendor("Mclean Inc")
    approval_id = request_approval(stored_invoice(), "wf-ap")
    assert decide(approval_id, "wf-boss", approve=True, comment="looks fine") == "approved"
    assert audit_actions("wf-boss") == ["approved"]

def test_reject_decision_is_stored():
    add_vendor("Mclean Inc")
    approval_id = request_approval(stored_invoice(), "wf-ap")
    assert decide(approval_id, "wf-boss", approve=False, comment="wrong amount") == "rejected"

def test_a_decided_request_cannot_be_decided_again():
    add_vendor("Mclean Inc")
    approval_id = request_approval(stored_invoice(), "wf-ap")
    decide(approval_id, "wf-boss", approve=True)
    with pytest.raises(WorkflowError):
        decide(approval_id, "wf-boss", approve=False)

def test_policy_rejected_invoice_cannot_be_approved():
    add_vendor("Bad Co", status="blocked")
    approval_id = request_approval(stored_invoice(seller="Bad Co"), "wf-ap")
    with pytest.raises(WorkflowError):
        decide(approval_id, "wf-boss", approve=True)
    with Session(engine) as s:
        assert s.get(ApprovalRecord, approval_id).status == "pending"
    assert audit_actions("wf-boss") == []

def test_request_for_unknown_invoice_fails():
    with pytest.raises(WorkflowError):
        request_approval(999999999, "wf-ap")
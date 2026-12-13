import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import ApprovalRecord, AuditRecord, Base, InvoiceRecord, VendorRecord, engine, save_invoice
from app.policy.vendors import add_vendor
from app.schemas.invoice import Invoice
from app.validate.validator import validate_invoice
from workflow.gateway import (
    GatewayError,
    PENDING_CONFIRMATIONS,
    gateway_confirm_decision,
    gateway_prepare_decision,
    gateway_request_approval,
)

STAFF = settings.ap_staff_key
BOSS = settings.approver_key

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
        s.execute(delete(AuditRecord))
        s.execute(delete(VendorRecord))
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("gw-test-%")))
        s.commit()
    PENDING_CONFIRMATIONS.clear()

@pytest.fixture(autouse=True)
def clean():
    wipe()
    yield
    wipe()

def stored_invoice(seller="Mclean Inc", number="1") -> int:
    return save_invoice("gw-test-1.jpg", validate_invoice(make_invoice(seller, number)))

def audit_actions():
    with Session(engine) as s:
        return [r.action for r in s.scalars(select(AuditRecord).order_by(AuditRecord.id)).all()]

def status_of(approval_id):
    with Session(engine) as s:
        return s.get(ApprovalRecord, approval_id).status

def test_invalid_key_is_refused_and_audited():
    with pytest.raises(GatewayError):
        gateway_request_approval("wrong-key", stored_invoice())
    assert audit_actions() == ["refused:request_approval"]

def test_ap_staff_can_request_but_cannot_decide():
    add_vendor("Mclean Inc")
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    with pytest.raises(GatewayError):
        gateway_prepare_decision(STAFF, approval_id, approve=True)
    assert status_of(approval_id) == "pending"
    assert audit_actions() == ["request_approval", "refused:decide"]

def test_prepare_changes_nothing_until_confirmed():
    add_vendor("Mclean Inc")
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    prepared = gateway_prepare_decision(BOSS, approval_id, approve=True)
    assert "confirmation_token" in prepared
    assert status_of(approval_id) == "pending"
    assert audit_actions() == ["request_approval"]

def test_confirmed_decision_executes_and_is_audited():
    add_vendor("Mclean Inc")
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    prepared = gateway_prepare_decision(BOSS, approval_id, approve=True)
    assert gateway_confirm_decision(BOSS, prepared["confirmation_token"]) == "approved"
    assert status_of(approval_id) == "approved"
    assert audit_actions() == ["request_approval", "approved"]

def test_token_cannot_be_used_twice():
    add_vendor("Mclean Inc")
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    token = gateway_prepare_decision(BOSS, approval_id, approve=True)["confirmation_token"]
    gateway_confirm_decision(BOSS, token)
    with pytest.raises(GatewayError):
        gateway_confirm_decision(BOSS, token)

def test_ap_staff_cannot_confirm_an_approvers_token():
    add_vendor("Mclean Inc")
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    token = gateway_prepare_decision(BOSS, approval_id, approve=True)["confirmation_token"]
    with pytest.raises(GatewayError):
        gateway_confirm_decision(STAFF, token)
    assert status_of(approval_id) == "pending"

def test_policy_rejected_invoice_cannot_even_be_prepared():
    add_vendor("Bad Co", status="blocked")
    approval_id = gateway_request_approval(STAFF, stored_invoice(seller="Bad Co"))
    with pytest.raises(GatewayError):
        gateway_prepare_decision(BOSS, approval_id, approve=True)
    assert status_of(approval_id) == "pending"

def test_review_case_needs_a_comment_to_approve():
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    with pytest.raises(GatewayError):
        gateway_prepare_decision(BOSS, approval_id, approve=True)
    prepared = gateway_prepare_decision(BOSS, approval_id, approve=True, comment="vendor confirmed by phone")
    assert gateway_confirm_decision(BOSS, prepared["confirmation_token"]) == "approved"

def test_reject_needs_no_comment():
    add_vendor("Mclean Inc")
    approval_id = gateway_request_approval(STAFF, stored_invoice())
    prepared = gateway_prepare_decision(BOSS, approval_id, approve=False)
    assert gateway_confirm_decision(BOSS, prepared["confirmation_token"]) == "rejected"
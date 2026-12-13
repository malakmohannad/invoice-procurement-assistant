import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import ApprovalRecord, AuditRecord, Base, InvoiceRecord, VendorRecord, engine, save_invoice
from app.mcp_server import (
    check_invoice_tool,
    confirm_decision_tool,
    prepare_decision_tool,
    request_approval_tool,
)
from app.policy.vendors import add_vendor
from app.schemas.invoice import Invoice
from app.validate.validator import validate_invoice
from workflow.gateway import PENDING_CONFIRMATIONS, GatewayError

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
        s.execute(delete(InvoiceRecord).where(InvoiceRecord.file_name.like("mcp-test-%")))
        s.commit()
    PENDING_CONFIRMATIONS.clear()

@pytest.fixture(autouse=True)
def clean():
    wipe()
    yield
    wipe()

def stored_invoice(seller="Mclean Inc", number="1") -> int:
    return save_invoice("mcp-test-1.jpg", validate_invoice(make_invoice(seller, number)))

def audit_actions():
    with Session(engine) as s:
        return [r.action for r in s.scalars(select(AuditRecord).order_by(AuditRecord.id)).all()]

def test_check_tool_returns_the_policy_decision():
    add_vendor("Mclean Inc")
    result = check_invoice_tool(STAFF, stored_invoice())
    assert result["decision"] == "approve"
    assert result["approver"] == "AP staff"

def test_check_tool_refuses_an_invalid_key():
    with pytest.raises(GatewayError):
        check_invoice_tool("wrong-key", stored_invoice())

def test_full_flow_through_the_tools():
    add_vendor("Mclean Inc")
    invoice_id = stored_invoice()
    approval_id = request_approval_tool(STAFF, invoice_id)["approval_id"]
    prepared = prepare_decision_tool(BOSS, approval_id, True)
    assert audit_actions() == ["request_approval"]
    result = confirm_decision_tool(BOSS, prepared["confirmation_token"])
    assert result == {"status": "approved"}
    assert audit_actions() == ["request_approval", "approved"]

def test_ap_staff_cannot_prepare_a_decision_through_the_tools():
    add_vendor("Mclean Inc")
    approval_id = request_approval_tool(STAFF, stored_invoice())["approval_id"]
    with pytest.raises(GatewayError):
        prepare_decision_tool(STAFF, approval_id, True)
    assert audit_actions() == ["request_approval", "refused:decide"]

def test_confirm_with_a_made_up_token_is_refused():
    with pytest.raises(GatewayError):
        confirm_decision_tool(BOSS, "not-a-real-token")
    assert audit_actions() == ["refused:confirm"]
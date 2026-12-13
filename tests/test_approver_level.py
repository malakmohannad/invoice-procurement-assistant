from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.db import ApprovalRecord, AuditRecord, engine
from workflow.gateway import (
    GatewayError,
    PENDING_CONFIRMATIONS,
    gateway_confirm_decision,
    gateway_prepare_decision,
)
import pytest

def _clean():
    with Session(engine) as session:
        session.execute(delete(ApprovalRecord))
        session.execute(delete(AuditRecord))
        session.commit()
    PENDING_CONFIRMATIONS.clear()

def _add_approval(required_approver: str) -> int:
    with Session(engine) as session:
        approval = ApprovalRecord(
            invoice_id=1,
            policy_decision="approve",
            required_approver=required_approver,
            requested_by="ap_staff",
        )
        session.add(approval)
        session.commit()
        return approval.id

def test_low_level_approver_cannot_decide_a_finance_director_invoice(monkeypatch):
    _clean()
    monkeypatch.setattr(settings, "approver_level", "department approver")
    approval_id = _add_approval("finance director")

    with pytest.raises(GatewayError):
        gateway_prepare_decision(settings.approver_key, approval_id, True)

    with Session(engine) as session:
        refusals = session.query(AuditRecord).filter(AuditRecord.action == "refused:decide").all()
    assert len(refusals) == 1
    assert "finance director" in refusals[0].detail

def test_finance_director_approver_can_decide_a_finance_director_invoice(monkeypatch):
    _clean()
    monkeypatch.setattr(settings, "approver_level", "finance director")
    approval_id = _add_approval("finance director")

    prepared = gateway_prepare_decision(settings.approver_key, approval_id, True)
    status = gateway_confirm_decision(settings.approver_key, prepared["confirmation_token"])
    assert status == "approved"
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db import ApprovalRecord, AuditRecord, engine, get_invoice
from app.policy.check import check_invoice_policy

class WorkflowError(Exception):
    pass

def _audit(session: Session, actor: str, action: str, invoice_id: int | None, detail: str = "") -> None:
    session.add(AuditRecord(actor=actor, action=action, invoice_id=invoice_id, detail=detail))

def request_approval(invoice_id: int, requested_by: str) -> int:
    invoice = get_invoice(invoice_id)
    if invoice is None:
        raise WorkflowError("invoice not found")
    result = check_invoice_policy(invoice, exclude_id=invoice_id)

    with Session(engine) as session:
        approval = ApprovalRecord(
            invoice_id=invoice_id,
            policy_decision=result["decision"],
            required_approver=result["approver"] or "",
            requested_by=requested_by,
        )
        session.add(approval)
        _audit(session, requested_by, "request_approval", invoice_id, f"policy decision: {result['decision']}")
        session.commit()
        return approval.id

def decide(approval_id: int, decided_by: str, approve: bool, comment: str = "") -> str:
    with Session(engine) as session:
        approval = session.get(ApprovalRecord, approval_id)
        if approval is None:
            raise WorkflowError("approval not found")
        if approval.status != "pending":
            raise WorkflowError(f"approval already {approval.status}")
        if approve and approval.policy_decision == "reject":
            raise WorkflowError("policy rejected this invoice; it cannot be approved")

        approval.status = "approved" if approve else "rejected"
        approval.decided_by = decided_by
        approval.comment = comment
        approval.decided_at = datetime.now(timezone.utc)
        _audit(session, decided_by, approval.status, approval.invoice_id, comment)
        session.commit()
        return approval.status
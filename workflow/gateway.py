import secrets

from sqlalchemy.orm import Session

from app.config import settings
from app.db import ApprovalRecord, AuditRecord, engine
from workflow.approvals import WorkflowError, decide, request_approval
from app.policy.approval import level_at_least

class GatewayError(Exception):
    pass

PENDING_CONFIRMATIONS: dict[str, dict] = {}

def role_for_key(api_key: str) -> str | None:
    if api_key == settings.ap_staff_key:
        return "ap_staff"
    if api_key == settings.approver_key:
        return "approver"
    return None

def _audit_refusal(actor: str, action: str, invoice_id: int | None, detail: str) -> None:
    with Session(engine) as session:
        session.add(AuditRecord(actor=actor, action=f"refused:{action}", invoice_id=invoice_id, detail=detail))
        session.commit()

def _refuse(actor: str, action: str, invoice_id: int | None, message: str):
    _audit_refusal(actor, action, invoice_id, message)
    raise GatewayError(message)

def gateway_request_approval(api_key: str, invoice_id: int) -> int:
    role = role_for_key(api_key)
    if role is None:
        _refuse("unknown", "request_approval", invoice_id, "invalid API key")
    try:
        return request_approval(invoice_id, role)
    except WorkflowError as error:
        _refuse(role, "request_approval", invoice_id, str(error))

def gateway_prepare_decision(api_key: str, approval_id: int, approve: bool, comment: str = "") -> dict:
    role = role_for_key(api_key)
    if role is None:
        _refuse("unknown", "decide", None, "invalid API key")
    if role != "approver":
        _refuse(role, "decide", None, "only an approver can decide")

    with Session(engine) as session:
        approval = session.get(ApprovalRecord, approval_id)
        if approval is None:
            _refuse(role, "decide", None, "approval not found")
        invoice_id = approval.invoice_id
        policy_decision = approval.policy_decision
        status = approval.status
        required_approver = approval.required_approver

    if status != "pending":
        _refuse(role, "decide", invoice_id, f"approval already {status}")
    if not level_at_least(settings.approver_level, required_approver):
        _refuse(role, "decide", invoice_id, f"this invoice needs a {required_approver}; your level is {settings.approver_level}")
    if approve and policy_decision == "reject":
        _refuse(role, "decide", invoice_id, "policy rejected this invoice; it cannot be approved")
    if approve and policy_decision == "review" and not comment.strip():
        _refuse(role, "decide", invoice_id, "a comment is required to approve an invoice flagged for review")

    token = secrets.token_hex(8)
    PENDING_CONFIRMATIONS[token] = {
        "approval_id": approval_id,
        "approve": approve,
        "comment": comment,
        "role": role,
    }
    action = "approve" if approve else "reject"
    return {
        "confirmation_token": token,
        "preview": f"{action} approval {approval_id} for invoice {invoice_id} (policy decision: {policy_decision})",
    }

def gateway_confirm_decision(api_key: str, token: str) -> str:
    role = role_for_key(api_key)
    if role is None:
        _refuse("unknown", "confirm", None, "invalid API key")
    pending = PENDING_CONFIRMATIONS.get(token)
    if pending is None:
        _refuse(role, "confirm", None, "unknown or already used confirmation token")
    if pending["role"] != role:
        _refuse(role, "confirm", None, "token belongs to another role")

    del PENDING_CONFIRMATIONS[token]
    try:
        return decide(pending["approval_id"], role, pending["approve"], pending["comment"])
    except WorkflowError as error:
        _refuse(role, "confirm", None, str(error))

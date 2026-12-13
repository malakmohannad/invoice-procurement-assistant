from app.policy.approval import invoice_approval_level
from app.policy.vendors import check_vendor
from app.schemas.invoice import Invoice
from app.policy.duplicates import check_duplicates

FLAG_SECTIONS = {
    "amount_not_readable": "RF-1.4",
    "total_does_not_match_items": "VT-1.3",
}

SEVERITY = {"ok": 0, "review": 1, "reject": 2}

def check_invoice_policy(invoice: Invoice, exclude_id: int | None = None) -> dict:
    findings = []

    for flag in invoice.flags:
        findings.append({
            "verdict": "review",
            "section": FLAG_SECTIONS.get(flag, "AP-1.4"),
            "reason": f"validator flag: {flag}",
        })
    if invoice.flags:
        findings.append({
            "verdict": "review",
            "section": "AP-1.4",
            "reason": "a flagged invoice must be reviewed by an approver",
        })

    findings.append(check_vendor(invoice))
    findings.extend(check_duplicates(invoice, exclude_id=exclude_id))
    level = invoice_approval_level(invoice)

    worst = max(findings, key=lambda f: SEVERITY[f["verdict"]])
    decision = {"ok": "approve", "review": "review", "reject": "reject"}[worst["verdict"]]

    return {
        "decision": decision,
        "approver": level["approver"] if level else None,
        "approval_section": level["section"] if level else None,
        "findings": findings,
    }
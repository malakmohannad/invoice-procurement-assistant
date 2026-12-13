from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.db import ApprovalRecord, AuditRecord, InvoiceRecord, engine
from app.main import app

client = TestClient(app)
STAFF = {"X-API-Key": settings.ap_staff_key}
APPROVER = {"X-API-Key": settings.approver_key}

def _clean():
    with Session(engine) as session:
        session.execute(delete(ApprovalRecord))
        session.execute(delete(AuditRecord))
        session.commit()

def _invoice_id() -> int:
    with Session(engine) as session:
        return session.query(InvoiceRecord).order_by(InvoiceRecord.id).first().id

def test_request_then_list_approvals():
    _clean()
    response = client.post(f"/invoices/{_invoice_id()}/approval", headers=STAFF)
    assert response.status_code == 200
    approval_id = response.json()["approval_id"]
    listed = client.get("/approvals", headers=STAFF).json()
    assert any(row["id"] == approval_id and row["status"] == "pending" for row in listed)

def test_missing_or_wrong_key_is_401():
    assert client.get("/approvals").status_code == 401
    assert client.get("/approvals", headers={"X-API-Key": "nope"}).status_code == 401

def test_ap_staff_cannot_prepare_a_decision():
    _clean()
    approval_id = client.post(f"/invoices/{_invoice_id()}/approval", headers=STAFF).json()["approval_id"]
    response = client.post(f"/approvals/{approval_id}/prepare", headers=STAFF, json={"approve": True, "comment": "x"})
    assert response.status_code == 403

def test_prepare_then_confirm_decides_once():
    _clean()
    approval_id = client.post(f"/invoices/{_invoice_id()}/approval", headers=STAFF).json()["approval_id"]
    prepared = client.post(
        f"/approvals/{approval_id}/prepare",
        headers=APPROVER,
        json={"approve": True, "comment": "vendor checked by phone"},
    )
    assert prepared.status_code == 200
    token = prepared.json()["confirmation_token"]
    status = [row for row in client.get("/approvals", headers=APPROVER).json() if row["id"] == approval_id][0]["status"]
    assert status == "pending"

    confirmed = client.post("/approvals/confirm", headers=APPROVER, json={"confirmation_token": token})
    assert confirmed.status_code == 200
    assert confirmed.json() == {"status": "approved"}

    again = client.post("/approvals/confirm", headers=APPROVER, json={"confirmation_token": token})
    assert again.status_code == 403
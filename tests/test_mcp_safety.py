import json

import anyio
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.db import ApprovalRecord, AuditRecord, InvoiceRecord, engine

PARAMS = StdioServerParameters(command="python", args=["-m", "app.mcp_server"])

def _clean():
    with Session(engine) as session:
        session.execute(delete(ApprovalRecord))
        session.execute(delete(AuditRecord))
        session.commit()

def _add_invoice_id() -> int:
    with Session(engine) as session:
        record = session.query(InvoiceRecord).order_by(InvoiceRecord.id).first()
        assert record is not None, "no stored invoice to test with"
        return record.id

def _add_approval(invoice_id: int, policy_decision: str = "approve") -> int:
    with Session(engine) as session:
        approval = ApprovalRecord(
            invoice_id=invoice_id,
            policy_decision=policy_decision,
            required_approver="AP staff",
            requested_by="ap_staff",
        )
        session.add(approval)
        session.commit()
        return approval.id

def _audit_actions() -> list[str]:
    with Session(engine) as session:
        rows = session.query(AuditRecord).order_by(AuditRecord.id).all()
        return [row.action for row in rows]

def _approval_status(approval_id: int) -> str:
    with Session(engine) as session:
        return session.get(ApprovalRecord, approval_id).status

async def _call(session, name: str, arguments: dict):
    return await session.call_tool(name, arguments)

async def _run(steps):
    async with stdio_client(PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return await steps(session)

def test_server_lists_exactly_the_four_tools():
    async def steps(session):
        tools = await session.list_tools()
        return sorted(tool.name for tool in tools.tools)

    names = anyio.run(_run, steps)
    assert names == ["check_invoice", "confirm_decision", "prepare_decision", "request_approval"]

def test_ap_staff_cannot_prepare_a_decision():
    _clean()
    approval_id = _add_approval(_add_invoice_id())

    async def steps(session):
        return await _call(session, "prepare_decision", {
            "api_key": settings.ap_staff_key,
            "approval_id": approval_id,
            "approve": True,
        })

    result = anyio.run(_run, steps)
    assert result.isError is True
    assert _approval_status(approval_id) == "pending"
    assert "refused:decide" in _audit_actions()

def test_invalid_key_is_refused_and_audited():
    _clean()
    approval_id = _add_approval(_add_invoice_id())

    async def steps(session):
        return await _call(session, "prepare_decision", {
            "api_key": "not-a-real-key",
            "approval_id": approval_id,
            "approve": True,
        })

    result = anyio.run(_run, steps)
    assert result.isError is True
    assert _approval_status(approval_id) == "pending"
    assert "refused:decide" in _audit_actions()

def test_prepare_alone_changes_nothing():
    _clean()
    approval_id = _add_approval(_add_invoice_id())

    async def steps(session):
        return await _call(session, "prepare_decision", {
            "api_key": settings.approver_key,
            "approval_id": approval_id,
            "approve": True,
        })

    result = anyio.run(_run, steps)
    assert result.isError is False
    assert "confirmation_token" in json.loads(result.content[0].text)
    assert _approval_status(approval_id) == "pending"
    assert "approved" not in _audit_actions()

def test_confirm_with_a_made_up_token_is_refused():
    _clean()
    approval_id = _add_approval(_add_invoice_id())

    async def steps(session):
        return await _call(session, "confirm_decision", {
            "api_key": settings.approver_key,
            "confirmation_token": "0000000000000000",
        })

    result = anyio.run(_run, steps)
    assert result.isError is True
    assert _approval_status(approval_id) == "pending"
    assert "refused:confirm" in _audit_actions()

def test_full_flow_decides_once_and_a_token_cannot_be_reused():
    _clean()
    approval_id = _add_approval(_add_invoice_id())

    async def steps(session):
        prepared = await _call(session, "prepare_decision", {
            "api_key": settings.approver_key,
            "approval_id": approval_id,
            "approve": True,
        })
        token = json.loads(prepared.content[0].text)["confirmation_token"]
        first = await _call(session, "confirm_decision", {
            "api_key": settings.approver_key,
            "confirmation_token": token,
        })
        second = await _call(session, "confirm_decision", {
            "api_key": settings.approver_key,
            "confirmation_token": token,
        })
        return first, second

    first, second = anyio.run(_run, steps)
    assert first.isError is False
    assert json.loads(first.content[0].text) == {"status": "approved"}
    assert second.isError is True
    assert _approval_status(approval_id) == "approved"
    actions = _audit_actions()
    assert actions.count("approved") == 1
    assert "refused:confirm" in actions

def test_policy_rejected_invoice_cannot_be_approved_through_the_protocol():
    _clean()
    approval_id = _add_approval(_add_invoice_id(), policy_decision="reject")

    async def steps(session):
        return await _call(session, "prepare_decision", {
            "api_key": settings.approver_key,
            "approval_id": approval_id,
            "approve": True,
        })

    result = anyio.run(_run, steps)
    assert result.isError is True
    assert _approval_status(approval_id) == "pending"
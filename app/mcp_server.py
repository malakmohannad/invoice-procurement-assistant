from mcp.server.fastmcp import FastMCP

from app.db import get_invoice
from app.policy.check import check_invoice_policy
from workflow.gateway import (
    GatewayError,
    gateway_confirm_decision,
    gateway_prepare_decision,
    gateway_request_approval,
    role_for_key,
)

mcp = FastMCP("procurement-assistant")

def check_invoice_tool(api_key: str, invoice_id: int) -> dict:
    if role_for_key(api_key) is None:
        raise GatewayError("invalid API key")
    invoice = get_invoice(invoice_id)
    if invoice is None:
        raise GatewayError("invoice not found")
    return check_invoice_policy(invoice, exclude_id=invoice_id)

def request_approval_tool(api_key: str, invoice_id: int) -> dict:
    return {"approval_id": gateway_request_approval(api_key, invoice_id)}

def prepare_decision_tool(api_key: str, approval_id: int, approve: bool, comment: str = "") -> dict:
    return gateway_prepare_decision(api_key, approval_id, approve, comment)

def confirm_decision_tool(api_key: str, confirmation_token: str) -> dict:
    return {"status": gateway_confirm_decision(api_key, confirmation_token)}

mcp.tool(name="check_invoice")(check_invoice_tool)
mcp.tool(name="request_approval")(request_approval_tool)
mcp.tool(name="prepare_decision")(prepare_decision_tool)
mcp.tool(name="confirm_decision")(confirm_decision_tool)

if __name__ == "__main__":
    mcp.run()
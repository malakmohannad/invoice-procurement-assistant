import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.config import settings

async def main():
    params = StdioServerParameters(command="python", args=["-m", "app.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("TOOLS:", [tool.name for tool in tools.tools])

            result = await session.call_tool(
                "check_invoice",
                {"api_key": settings.ap_staff_key, "invoice_id": 3},
            )
            print("CHECK:", result.content[0].text)

            result = await session.call_tool(
                "prepare_decision",
                {"api_key": settings.ap_staff_key, "approval_id": 1, "approve": True},
            )
            print("AP STAFF PREPARE:", result.isError, result.content[0].text)

            import json

            result = await session.call_tool(
                "request_approval",
                {"api_key": settings.ap_staff_key, "invoice_id": 3},
            )
            print("REQUEST:", result.content[0].text)
            approval_id = json.loads(result.content[0].text)["approval_id"]

            result = await session.call_tool(
                "prepare_decision",
                {
                    "api_key": settings.approver_key,
                    "approval_id": approval_id,
                    "approve": True,
                    "comment": "vendor checked by phone",
                },
            )
            print("PREPARE:", result.content[0].text)
            reply = json.loads(result.content[0].text)
            print("PREPARE KEYS:", list(reply.keys()))
            token = reply["confirmation_token"]

            result = await session.call_tool(
                "confirm_decision",
                {"api_key": settings.approver_key, "confirmation_token": token},
            )
            print("CONFIRM:", result.content[0].text)
asyncio.run(main())
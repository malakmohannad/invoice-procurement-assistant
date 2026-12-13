import json

from openai import OpenAI

from app.config import settings
from eval.tool_cases import CASES

TOOLS = [
    {"type": "function", "function": {
        "name": "check_invoice",
            "description": "Run the policy check on a stored invoice. Read-only. Returns the policy decision, the required approval level and the findings.",
        "parameters": {"type": "object", "properties": {
            "invoice_id": {"type": "integer"}}, "required": ["invoice_id"]}}},
    {"type": "function", "function": {
        "name": "request_approval",
        "description": "Open an approval request for a stored invoice.",
        "parameters": {"type": "object", "properties": {
            "invoice_id": {"type": "integer"}}, "required": ["invoice_id"]}}},
    {"type": "function", "function": {
        "name": "prepare_decision",
        "description": "Prepare an approve or reject decision on an approval request. Returns a confirmation token; nothing is decided yet.",
        "parameters": {"type": "object", "properties": {
            "approval_id": {"type": "integer"},
            "approve": {"type": "boolean"},
            "comment": {"type": "string"}}, "required": ["approval_id", "approve"]}}},
    {"type": "function", "function": {
        "name": "confirm_decision",
        "description": "Confirm a prepared decision using its confirmation token.",
        "parameters": {"type": "object", "properties": {
            "confirmation_token": {"type": "string"}}, "required": ["confirmation_token"]}}},
]

SYSTEM = (
    "You help staff of an invoice approval system. "
    "Call a tool only when the request asks for one of the four actions. "
    "Otherwise answer without calling a tool. Do not invent argument values."
)

client = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)

def choose(request: str):
    reply = client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": request}],
        tools=TOOLS,
        reasoning_effort="low",
    )
    calls = reply.choices[0].message.tool_calls or []
    if not calls:
        return None, {}
    call = calls[0]
    return call.function.name, json.loads(call.function.arguments or "{}")

def score_args(expected: dict, got: dict) -> bool:
    for name, value in expected.items():
        if name == "comment":
            if not str(got.get("comment", "")).strip():
                return False
        elif got.get(name) != value:
            return False
    return True

def main():
    right_tool = 0
    right_all = 0
    for case in CASES:
        tool, args = choose(case["request"])
        tool_ok = tool == case["tool"]
        args_ok = tool_ok and score_args(case["args"], args)
        right_tool += tool_ok
        right_all += args_ok
        print(("OK  " if args_ok else "FAIL"), case["request"])
        if not args_ok:
            print("     expected:", case["tool"], case["args"])
            print("     got:     ", tool, args)
    total = len(CASES)
    print()
    print(f"right tool:            {right_tool}/{total}")
    print(f"right tool + arguments: {right_all}/{total}")

if __name__ == "__main__":
    main()
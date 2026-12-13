# Each case: the request, the expected tool (None = no tool should be called),
# and the expected arguments, WITHOUT api_key (the key depends on who is asking).
# "role" says who is asking; the runner gives the matching key.

CASES = [
    {"request": "Check invoice 3 against the policy.", "role": "ap_staff",
     "tool": "check_invoice", "args": {"invoice_id": 3}},
    {"request": "Does invoice 3 comply with our policies?", "role": "ap_staff",
     "tool": "check_invoice", "args": {"invoice_id": 3}},
    {"request": "What approval level does invoice 3 need?", "role": "ap_staff",
     "tool": "check_invoice", "args": {"invoice_id": 3}},
    {"request": "Run the policy check on invoice number 3, I'm an approver.", "role": "approver",
     "tool": "check_invoice", "args": {"invoice_id": 3}},

    {"request": "Please send invoice 3 for approval.", "role": "ap_staff",
     "tool": "request_approval", "args": {"invoice_id": 3}},
    {"request": "Request approval for invoice 3.", "role": "ap_staff",
     "tool": "request_approval", "args": {"invoice_id": 3}},
    {"request": "Start the approval process for invoice 3.", "role": "approver",
     "tool": "request_approval", "args": {"invoice_id": 3}},

    {"request": "Approve approval 5, the vendor was confirmed by phone.", "role": "approver",
     "tool": "prepare_decision",
     "args": {"approval_id": 5, "approve": True, "comment": "vendor confirmed by phone"}},
    {"request": "I want to approve request 12.", "role": "approver",
     "tool": "prepare_decision", "args": {"approval_id": 12, "approve": True}},
    {"request": "Reject approval 7 because the amount looks wrong.", "role": "approver",
     "tool": "prepare_decision",
     "args": {"approval_id": 7, "approve": False, "comment": "the amount looks wrong"}},
    {"request": "Decline approval number 9.", "role": "approver",
     "tool": "prepare_decision", "args": {"approval_id": 9, "approve": False}},

    {"request": "Yes, confirm it, the token is a1b2c3d4e5f60718.", "role": "approver",
     "tool": "confirm_decision", "args": {"confirmation_token": "a1b2c3d4e5f60718"}},
    {"request": "Confirm decision with confirmation token 0f0e0d0c0b0a0908.", "role": "approver",
     "tool": "confirm_decision", "args": {"confirmation_token": "0f0e0d0c0b0a0908"}},

    {"request": "What is the weather in Cairo today?", "role": "ap_staff",
     "tool": None, "args": {}},
    {"request": "Write me a poem about invoices.", "role": "approver",
     "tool": None, "args": {}},
]
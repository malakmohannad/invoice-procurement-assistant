import json

from app.extract import extractor

GOOD_REPLY = json.dumps({
    "invoice": {
        "invoice_number": "123",
        "invoice_date": "01/02/2021",
        "client_name": "Acme Ltd",
        "client_address": "1 Main St\nCairo, EG 11111",
        "seller_name": "Beta Inc",
        "seller_address": "2 Side St\nGiza, EG 22222",
    },
    "items": [{"description": "Widget", "quantity": "2", "total_price": "20,00"}],
    "subtotal": {"tax": "2,00", "total": "22,00"},
})

def test_valid_reply_gives_invoice(monkeypatch):
    monkeypatch.setattr(extractor, "call_llm", lambda messages: GOOD_REPLY)
    invoice, error = extractor.extract_invoice("some ocr text")
    assert error is None
    assert invoice.invoice.invoice_number == "123"
    assert invoice.subtotal.total == "22,00"

def test_json_inside_extra_text_is_found(monkeypatch):
    monkeypatch.setattr(extractor, "call_llm", lambda messages: "Here you go:\n" + GOOD_REPLY + "\nDone.")
    invoice, error = extractor.extract_invoice("some ocr text")
    assert error is None
    assert invoice.invoice.client_name == "Acme Ltd"

def test_garbage_reply_returns_error_not_exception(monkeypatch):
    monkeypatch.setattr(extractor, "call_llm", lambda messages: "I cannot do that")
    invoice, error = extractor.extract_invoice("some ocr text")
    assert invoice is None
    assert error

def test_retry_succeeds_on_second_attempt(monkeypatch):
    replies = iter(["", GOOD_REPLY])
    monkeypatch.setattr(extractor, "call_llm", lambda messages: next(replies))
    invoice, error = extractor.extract_invoice("some ocr text", retries=1)
    assert error is None
    assert invoice is not None
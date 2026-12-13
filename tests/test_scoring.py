from eval.scoring import score_invoice, aggregate

TRUTH = {
    "invoice": {
        "client_name": "Smith LLC", "client_address": "1 Main St",
        "seller_name": "Acme Inc", "seller_address": "9 Side Rd",
        "invoice_number": "123", "invoice_date": "02/23/2021",
    },
    "items": [{"description": "Widget", "quantity": "2", "total_price": "1 025,61"}],
    "subtotal": {"tax": "102,56", "total": "1 128,17"},
}

def test_identical_scores_all_true():
    assert all(score_invoice(TRUTH, TRUTH).values())

def test_formatting_differences_are_not_errors():
    pred = {
        "invoice": {**TRUTH["invoice"], "client_name": "  smith llc ", "invoice_date": "2021-02-23"},
        "items": [{"description": "Widget", "quantity": "2.00", "total_price": "1025.61"}],
        "subtotal": {"tax": "102.56", "total": "1128.17"},
    }
    assert all(score_invoice(TRUTH, pred).values())

def test_real_errors_are_caught():
    pred = {
        "invoice": {**TRUTH["invoice"], "invoice_number": "124"},
        "items": [],
        "subtotal": {"tax": "102,56", "total": "1 200,00"},
    }
    r = score_invoice(TRUTH, pred)
    assert r["invoice.invoice_number"] is False
    assert r["subtotal.total"] is False
    assert r["items.count"] is False
    assert r["items.0.total_price"] is False
    assert r["subtotal.tax"] is True

def test_aggregate_computes_accuracy():
    rep = aggregate([{"a": True}, {"a": False}, {"a": True}, {"a": True}])
    assert rep["a"]["correct"] == 3 and rep["a"]["total"] == 4
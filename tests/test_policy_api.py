from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def test_policy_ask_returns_answer_with_sections():
    response = client.post("/policy/ask", json={"question": "Who must approve an invoice of 15,000 USD?"})
    assert response.status_code == 200
    body = response.json()
    assert "AP-1.2" in body["answer"]
    assert "AP-1.2" in body["sections"]

def test_policy_ask_rejects_empty_question():
    response = client.post("/policy/ask", json={"question": "   "})
    assert response.status_code == 422
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from app.extract.extractor import extract_invoice
from app.ocr.paddle import ocr_image
from app.validate.validator import validate_invoice
from app.db import get_invoice, init_db, list_approvals, list_invoices, save_invoice
from workflow.gateway import (
    GatewayError,
    gateway_confirm_decision,
    gateway_prepare_decision,
    gateway_request_approval,
    role_for_key,
)
from app.rag.answer import answer_question
from app.policy.check import check_invoice_policy

app = FastAPI(title="Invoice & Procurement Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/invoices")
def invoices():
    return list_invoices()

@app.get("/invoices/{invoice_id}")
def invoice_detail(invoice_id: int):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="invoice not found")
    return {"id": invoice_id, **invoice.model_dump()}

@app.post("/extract")
def extract(file: UploadFile = File(...)):
    suffix = Path(file.filename or "invoice.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file.file.read())
        tmp_path = Path(tmp.name)
    try:
        text = ocr_image(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    invoice, error = extract_invoice(text)
    if invoice is None:
        raise HTTPException(status_code=422, detail=f"Extraction failed: {error}")

    invoice = validate_invoice(invoice)
    record_id = save_invoice(file.filename or "upload", invoice)
    return {"id": record_id, **invoice.model_dump()}

@app.post("/invoices/{invoice_id}/check")
def check_invoice(invoice_id: int):
    invoice = get_invoice(invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="invoice not found")
    return check_invoice_policy(invoice, exclude_id=invoice_id)

class PrepareBody(BaseModel):
    approve: bool
    comment: str = ""

class ConfirmBody(BaseModel):
    confirmation_token: str

def require_role(x_api_key: str | None) -> str:
    role = role_for_key(x_api_key or "")
    if role is None:
        raise HTTPException(status_code=401, detail="invalid or missing API key")
    return role

@app.get("/approvals")
def approvals(x_api_key: str | None = Header(default=None)):
    require_role(x_api_key)
    return list_approvals()

@app.post("/invoices/{invoice_id}/approval")
def request_invoice_approval(invoice_id: int, x_api_key: str | None = Header(default=None)):
    require_role(x_api_key)
    try:
        return {"approval_id": gateway_request_approval(x_api_key, invoice_id)}
    except GatewayError as error:
        raise HTTPException(status_code=403, detail=str(error))

@app.post("/approvals/confirm")
def confirm_approval(body: ConfirmBody, x_api_key: str | None = Header(default=None)):
    require_role(x_api_key)
    try:
        return {"status": gateway_confirm_decision(x_api_key, body.confirmation_token)}
    except GatewayError as error:
        raise HTTPException(status_code=403, detail=str(error))

@app.post("/approvals/{approval_id}/prepare")
def prepare_approval(approval_id: int, body: PrepareBody, x_api_key: str | None = Header(default=None)):
    require_role(x_api_key)
    try:
        return gateway_prepare_decision(x_api_key, approval_id, body.approve, body.comment)
    except GatewayError as error:
        raise HTTPException(status_code=403, detail=str(error))

class AskBody(BaseModel):
    question: str

@app.post("/policy/ask")
def ask_policy(body: AskBody):
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="question is empty")
    result = answer_question(question)
    return {"answer": result["answer"], "sections": result["sections"]}
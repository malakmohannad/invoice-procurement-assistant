import json

from pydantic import ValidationError

from app.extract.llm import call_llm
from app.extract.prompt import build_messages
from app.schemas.invoice import Invoice

def _find_json(text: str) -> str:
    """Return the part of the text between the first { and the last }."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON object found in model output")
    return text[start : end + 1]

def extract_invoice(ocr_text: str, retries: int = 1):
    last_error = None
    for _ in range(retries + 1):
        raw = call_llm(build_messages(ocr_text))
        try:
            data = json.loads(_find_json(raw))
            return Invoice.model_validate(data), None
        except (ValueError, ValidationError) as e:
            last_error = f"{type(e).__name__}: {str(e)[:200]}"
    return None, last_error
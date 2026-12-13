import pytest

from app.config import settings
from app.data.loader import load_all
from app.schemas.invoice import Invoice

@pytest.fixture(scope="module")
def records():
    return load_all(settings.data_dir, settings.images_dir)

def test_all_ground_truth_validates(records):
    failures = []
    for r in records:
        try:
            Invoice.model_validate(r.truth)
        except Exception as e:
            failures.append((r.file_name, str(e)[:200]))
    assert not failures, failures[:5]

def test_money_helpers_on_known_invoice(records):
    r = next(x for x in records if x.file_name == "batch1-0500.jpg")
    inv = Invoice.model_validate(r.truth)
    assert str(inv.subtotal.total_amount()) == "34486.08"
    assert str(inv.subtotal.tax_amount()) == "3135.10"
    assert str(inv.items[3].total()) == "34320.00"

def test_missing_required_field_fails():
    with pytest.raises(Exception):
        Invoice.model_validate({"invoice": {}, "items": [], "subtotal": {}})
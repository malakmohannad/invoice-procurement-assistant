from pathlib import Path

from app.config import settings
from app.ocr.paddle import ocr_image

SAMPLE = Path(settings.images_dir) / "batch1_1" / "batch1-0360.jpg"

def test_ocr_reads_sample_invoice():
    text = ocr_image(SAMPLE)
    assert "58126171" in text
    assert "GB56KJLZ66858512202986" in text
    assert "33 972,73" in text
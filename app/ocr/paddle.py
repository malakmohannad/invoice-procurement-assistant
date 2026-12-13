from functools import lru_cache
from pathlib import Path

from paddleocr import PaddleOCR

@lru_cache(maxsize=1)
def _get_engine() -> PaddleOCR:
    return PaddleOCR(
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
    )

def ocr_image(image_path: str | Path) -> str:
    result = _get_engine().predict(str(image_path))
    lines = result[0]["rec_texts"]
    return "\n".join(lines)

def find_image(images_dir: str | Path, file_name: str) -> Path:
    matches = list(Path(images_dir).rglob(file_name))
    if not matches:
        raise FileNotFoundError(f"{file_name} not found under {images_dir}")
    return matches[0]
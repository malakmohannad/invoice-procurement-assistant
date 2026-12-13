import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


@dataclass
class InvoiceRecord:
    file_name: str
    truth: dict | None       
    ocr_text: str
    source_csv: str
    image_path: Path | None  
    json_error: str | None = None


def index_images(images_dir: str | Path) -> dict[str, Path]:
    """Map file name -> path for every jpg under images_dir (any depth)."""
    root = Path(images_dir)
    index: dict[str, Path] = {}
    if not root.exists():
        return index
    for p in root.rglob("*"):
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            index[p.name] = p
    return index


def load_csv(csv_path: str | Path, image_index: dict[str, Path]) -> list[InvoiceRecord]:
    records: list[InvoiceRecord] = []
    csv_path = Path(csv_path)
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = (row.get("File Name") or "").strip()
            if not name:
                continue
            raw_json = row.get("Json Data") or ""
            truth, err = None, None
            try:
                truth = json.loads(raw_json)
            except json.JSONDecodeError as e:
                err = str(e)
            records.append(
                InvoiceRecord(
                    file_name=name,
                    truth=truth,
                    ocr_text=(row.get("OCRed Text") or "").strip(),
                    source_csv=csv_path.name,
                    image_path=image_index.get(name),
                    json_error=err,
                )
            )
    return records


def load_all(data_dir: str | Path, images_dir: str | Path) -> list[InvoiceRecord]:
    idx = index_images(images_dir)
    out: list[InvoiceRecord] = []
    for csv_file in sorted(Path(data_dir).glob("batch1_*.csv")):
        out.extend(load_csv(csv_file, idx))

    seen: set[str] = set()
    unique: list[InvoiceRecord] = []
    for r in out:
        if r.file_name in seen:
            continue
        seen.add(r.file_name)
        unique.append(r)
    return unique

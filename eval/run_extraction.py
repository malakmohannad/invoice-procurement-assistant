import argparse
import json
from pathlib import Path

from app.config import settings
from app.data.loader import load_all
from app.extract.extractor import extract_invoice
from app.ocr.paddle import  find_image,ocr_image
from app.schemas.invoice import Invoice
from eval.scoring import aggregate, score_invoice

CACHE_ROOT = Path(settings.data_dir) / "extractions"

def main(n: int, ocr: str) -> None:
    records = load_all(settings.data_dir, settings.images_dir)
    by_name = {r.file_name: r for r in records}
    splits = json.loads((Path(settings.splits_dir) / "splits.json").read_text())
    dev = [by_name[name] for name in splits["dev"]][:n]

    cache_dir = CACHE_ROOT if ocr == "dataset" else CACHE_ROOT / ocr
    cache_dir.mkdir(parents=True, exist_ok=True)
    results, failures = [], []
    for r in dev:
        cache_file = cache_dir / f"{r.file_name}.json"
        if cache_file.exists():
            invoice = Invoice.model_validate_json(cache_file.read_text(encoding="utf-8"))
        else:
            if ocr == "paddle":
                text = ocr_image(find_image(settings.images_dir, r.file_name))
            else:
                text = r.ocr_text
            invoice, error = extract_invoice(text)
            if invoice is None:
                failures.append((r.file_name, error))
                results.append(score_invoice(r.truth, {}))  # counts as all wrong
                continue
            cache_file.write_text(invoice.model_dump_json(), encoding="utf-8")
        results.append(score_invoice(r.truth, invoice.model_dump()))

    print(f"OCR: {ocr}   Invoices run: {len(dev)}   failed to parse: {len(failures)}")
    for name, err in failures:
        print("  FAILED", name, err)
    report = aggregate(results)
    for name, row in sorted(report.items()):
        print(f"{name:28s} {row['correct']:5d} / {row['total']:5d}  {row['accuracy']:.1%}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=5)
    parser.add_argument("--ocr", choices=["dataset", "paddle"], default="dataset")
    args = parser.parse_args()
    main(args.n, args.ocr)
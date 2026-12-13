"""Audit the dataset and create reproducible dev / test / gold splits."""
import json
import random
from collections import Counter
from pathlib import Path

from app.config import settings
from app.data.loader import load_all

SEED = 42
DEV_SIZE = 100
TEST_SIZE = 200
GOLD_SIZE = 30   


def main():
    records = load_all(settings.data_dir, settings.images_dir)
    print(f"Total rows: {len(records)}")
    print("Rows per CSV:", dict(Counter(r.source_csv for r in records)))

    names = [r.file_name for r in records]
    dupes = [n for n, c in Counter(names).items() if c > 1]
    print(f"Duplicate file names: {len(dupes)} {dupes[:5]}")

    bad_json = [r for r in records if r.truth is None]
    print(f"Unparsable JSON: {len(bad_json)} {[r.file_name for r in bad_json[:5]]}")

    no_img = [r for r in records if r.image_path is None]
    print(f"Rows with no matching image: {len(no_img)} {[r.file_name for r in no_img[:5]]}")

    empty_ocr = [r for r in records if not r.ocr_text]
    print(f"Rows with empty OCR text: {len(empty_ocr)}")

    # Top-level shape check
    expected = {"invoice", "items", "subtotal", "payment_instructions"}
    odd = [r.file_name for r in records if r.truth and set(r.truth) != expected]
    print(f"Rows whose JSON keys differ from {sorted(expected)}: {len(odd)} {odd[:5]}")

    # Field fill-rate (how often is each invoice field non-empty?)
    filled = Counter()
    n_ok = 0
    for r in records:
        if not r.truth:
            continue
        n_ok += 1
        for k, v in r.truth.get("invoice", {}).items():
            if v not in ("", None):
                filled[f"invoice.{k}"] += 1
        for k, v in r.truth.get("subtotal", {}).items():
            if v not in ("", None):
                filled[f"subtotal.{k}"] += 1
        for k, v in r.truth.get("payment_instructions", {}).items():
            if v not in ("", None):
                filled[f"payment.{k}"] += 1
    print("\nField fill rate:")
    for k, c in sorted(filled.items()):
        print(f"  {k:28s} {c:5d} / {n_ok}  ({100 * c / max(n_ok, 1):.0f}%)")

    # Splits: only use rows that are usable (valid JSON)
    usable = sorted(r.file_name for r in records if r.truth is not None)
    rng = random.Random(SEED)
    rng.shuffle(usable)
    dev = usable[:DEV_SIZE]
    test = usable[DEV_SIZE:DEV_SIZE + TEST_SIZE]
    gold = dev[:GOLD_SIZE]

    out = Path(settings.splits_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "splits.json").write_text(
        json.dumps({"seed": SEED, "dev": dev, "test": test, "gold": gold}, indent=2)
    )
    print(f"\nSaved splits -> {out / 'splits.json'}  "
          f"(dev={len(dev)}, test={len(test)}, gold={len(gold)})")


if __name__ == "__main__":
    main()
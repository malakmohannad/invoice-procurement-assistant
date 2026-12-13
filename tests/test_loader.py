import csv
import json

from app.data.loader import load_csv


def _write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["File Name", "Json Data", "OCRed Text"])
        w.writerows(rows)


def test_load_csv_parses_rows_and_links_images(tmp_path):
    img = tmp_path / "a.jpg"
    img.write_bytes(b"x")
    truth = {"invoice": {"invoice_number": "1"}, "items": [],
             "subtotal": {}, "payment_instructions": {}}
    p = tmp_path / "batch1_1.csv"
    _write_csv(p, [["a.jpg", json.dumps(truth), "Invoice no: 1"],
                   ["b.jpg", "{not json", "text"]])

    recs = load_csv(p, {"a.jpg": img})
    assert len(recs) == 2
    assert recs[0].truth["invoice"]["invoice_number"] == "1"
    assert recs[0].image_path == img
    assert recs[1].truth is None and recs[1].json_error
    assert recs[1].image_path is None

def test_no_duplicate_file_names():
    from app.config import settings
    from app.data.loader import load_all
    rows = load_all(settings.data_dir, settings.images_dir)
    names = [r.file_name for r in rows]
    assert len(names) == len(set(names))
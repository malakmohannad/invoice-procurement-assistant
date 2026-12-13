from app.data.normalize import money_equal, norm_str, parse_date

def _same_text(a, b) -> bool:
    return norm_str(a) == norm_str(b)

def _same_date(a, b) -> bool:
    return parse_date(a) == parse_date(b)

def _same_money(a, b) -> bool:
    return money_equal(a, b)

HEADER_FIELDS = {
    "client_name": _same_text,
    "client_address": _same_text,
    "seller_name": _same_text,
    "seller_address": _same_text,
    "invoice_number": _same_text,
    "invoice_date": _same_date,
}

SUBTOTAL_FIELDS = {
    "tax": _same_money,
    "total": _same_money,
}

def score_invoice(truth: dict, pred: dict) -> dict:
    """Return {field_name: True/False} for every scored field."""
    results = {}

    t_head, p_head = truth.get("invoice", {}), pred.get("invoice", {})
    for field, same in HEADER_FIELDS.items():
        results[f"invoice.{field}"] = same(t_head.get(field), p_head.get(field))

    t_sub, p_sub = truth.get("subtotal", {}), pred.get("subtotal", {})
    for field, same in SUBTOTAL_FIELDS.items():
        results[f"subtotal.{field}"] = same(t_sub.get(field), p_sub.get(field))

    t_items, p_items = truth.get("items", []), pred.get("items", [])
    results["items.count"] = len(t_items) == len(p_items)
    for i, t_item in enumerate(t_items):
        p_item = p_items[i] if i < len(p_items) else {}
        results[f"items.{i}.quantity"] = _same_money(t_item.get("quantity"), p_item.get("quantity"))
        results[f"items.{i}.total_price"] = _same_money(t_item.get("total_price"), p_item.get("total_price"))

    return results

def aggregate(all_results: list[dict]) -> dict:
    """Turn a list of per-invoice results into accuracy per field."""
    totals: dict[str, list[int]] = {}
    for results in all_results:
        for name, ok in results.items():
            key = "items.*." + name.split(".", 2)[2] if name.startswith("items.") and name != "items.count" else name
            hit, seen = totals.setdefault(key, [0, 0])
            totals[key] = [hit + int(ok), seen + 1]
    return {k: {"correct": h, "total": n, "accuracy": round(h / n, 4)} for k, (h, n) in totals.items()}

if __name__ == "__main__":
    from app.config import settings
    from app.data.loader import load_all

    records = load_all(settings.data_dir, settings.images_dir)
    results = [score_invoice(r.truth, r.truth) for r in records]
    report = aggregate(results)
    for name, row in sorted(report.items()):
        print(f"{name:28s} {row['correct']:6d} / {row['total']:6d}  {row['accuracy']:.1%}")
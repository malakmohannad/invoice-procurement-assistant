import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


def parse_money(value) -> Decimal | None:
    """'34 320.00' -> 34320.00 ; '3 135,10' -> 3135.10 ; '1,234.56' -> 1234.56 ;
    '$ 211,77' -> 211.77 ; '' -> None."""
    if value is None:
        return None
    s = str(value).strip()
    if s == "":
        return None
    s = re.sub(r"[^\d.,\-]", "", s.replace("\u00a0", " ").replace(" ", ""))
    if s in ("", "-", ".", ","):
        return None

    has_dot, has_comma = "." in s, "," in s
    if has_dot and has_comma:
        # the right-most separator is the decimal one
        if s.rfind(".") > s.rfind(","):
            s = s.replace(",", "")
        else:
            s = s.replace(".", "").replace(",", ".")
    elif has_comma:
        # '3135,10' (decimal) vs '1,234' (thousands)
        head, _, tail = s.rpartition(",")
        if len(tail) == 3 and head and "," not in head and len(head) <= 3:
            s = s.replace(",", "")        # 1,234 -> thousands
        else:
            s = s.replace(",", ".")       # 3135,10 -> decimal
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def money_equal(a, b, tol: Decimal = Decimal("0.01")) -> bool:
    da, db = parse_money(a), parse_money(b)
    if da is None and db is None:
        return True
    if da is None or db is None:
        return False
    return abs(da - db) <= tol


def parse_date(value) -> str | None:
    """MM/DD/YYYY (dataset format) or ISO -> 'YYYY-MM-DD'. Unparsable -> None."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d.%m.%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def norm_str(value) -> str:
    """Lowercase, drop . : ; characters, collapse whitespace/newlines, strip."""
    if value is None:
        return ""
    s = re.sub(r"[.:;]", "", str(value))
    return re.sub(r"\s+", " ", s).strip().lower()
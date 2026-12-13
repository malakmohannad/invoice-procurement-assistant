from decimal import Decimal

import pytest

from app.data.normalize import money_equal, norm_str, parse_date, parse_money


@pytest.mark.parametrize("raw,expected", [
    ("46.55", "46.55"),
    ("1,00", "1.00"),
    ("34 320.00", "34320.00"),
    ("3 135,10", "3135.10"),
    ("34 486,08", "34486.08"),
    ("1783.81", "1783.81"),
    ("1,234.56", "1234.56"),
    ("1.234,56", "1234.56"),
    ("$ 211,77", "211.77"),
    ("9 631,87", "9631.87"),
    ("1,234", "1234"),
])
def test_parse_money(raw, expected):
    assert parse_money(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", ["", None, "   ", "abc"])
def test_parse_money_empty(raw):
    assert parse_money(raw) is None


def test_money_equal_tolerance_and_empty():
    assert money_equal("3 135,10", "3135.10")
    assert money_equal("10.00", "10.005")
    assert not money_equal("10.00", "10.50")
    assert money_equal("", None)
    assert not money_equal("", "5")


def test_parse_date():
    assert parse_date("02/23/2021") == "2021-02-23"
    assert parse_date("2021-02-23") == "2021-02-23"
    assert parse_date("") is None
    assert parse_date("garbage") is None


def test_norm_str():
    assert norm_str("  Lake John,\nWV   84178 ") == "lake john, wv 84178"
    assert norm_str(None) == ""

def test_norm_str_ignores_dot_and_colon():
    assert norm_str("Apt. 599") == norm_str("Apt: 599")
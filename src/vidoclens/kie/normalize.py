"""Registered normalization (configs/kie/synthetic_kie_v1.json); null when ambiguous."""

import datetime as dt
import re
import unicodedata

CURRENCY = re.compile(r"(?i)(vnđ|vnd|đồng|đ|₫)")
GROUPED = re.compile(r"^\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*$")


def currency(raw: str | None) -> str | None:
    return "VND" if raw and CURRENCY.search(unicodedata.normalize("NFC", raw)) else None


def total_amount(raw: str | None) -> str | None:
    if not raw:
        return None
    text = unicodedata.normalize("NFC", raw)
    explicit = CURRENCY.search(text) is not None
    text = re.sub(r"\s+", "", CURRENCY.sub("", text))
    if re.fullmatch(r"\d+", text):
        return str(int(text))
    match = GROUPED.fullmatch(text)
    if not match:
        return None
    groups = text.count(match.group(1))
    if groups >= 2 or explicit:
        return str(int(re.sub(r"\D", "", text)))
    return None  # e.g. "1.234": thousands or decimal is not decidable from the text


DATE_PATTERNS = (
    (re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$"), "dmy"),
    (re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})$"), "dmy"),
    (re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$"), "dmy"),
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$"), "ymd"),
)


def timestamp(raw: str | None) -> str | None:
    if not raw:
        return None
    text = unicodedata.normalize("NFC", raw).strip()
    for pattern, order in DATE_PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            a, b, c = (int(x) for x in match.groups())
            year, month, day = (c, b, a) if order == "dmy" else (a, b, c)
            try:
                return dt.date(year, month, day).isoformat()
            except ValueError:
                return None
    return None


NORMALIZERS = {"total_amount": total_amount, "timestamp": timestamp}


def normalize(field: str, raw: str | None) -> str | None:
    function = NORMALIZERS.get(field)
    return function(raw) if function else None

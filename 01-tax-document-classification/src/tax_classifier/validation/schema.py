"""Parsing helpers and schema-level normalization without mutating source rows."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


def split_labels(value: str, separator: str = ";") -> list[str]:
    """Split a semicolon-delimited label cell while preserving source data."""
    return [part.strip() for part in value.split(separator) if part.strip()]


def parse_decimal(value: str) -> Decimal:
    """Parse dot-decimal or documented European monetary text."""
    candidate = value.strip()
    if not candidate:
        raise ValueError("empty monetary value")
    candidate = re.sub(r"\s*EUR$", "", candidate, flags=re.IGNORECASE).strip()
    if "," in candidate:
        if not re.fullmatch(r"-?\d{1,3}(?:\.\d{3})*,\d{2}|-?\d+,\d{2}", candidate):
            raise ValueError("invalid localized monetary format")
        candidate = candidate.replace(".", "").replace(",", ".")
    elif not re.fullmatch(r"-?\d+(?:\.\d{1,2})?", candidate):
        raise ValueError("invalid monetary format")
    try:
        return Decimal(candidate)
    except InvalidOperation as error:
        raise ValueError("invalid monetary value") from error


def parse_date_value(
    value: str,
    canonical_format: str,
    alternate_formats: list[str] | None = None,
) -> tuple[date | datetime | None, str]:
    """Parse a date while returning whether the representation was alternate."""
    candidate = value.strip()
    if not candidate:
        return None, "missing"
    formats = [(canonical_format, "canonical")]
    formats.extend((fmt, "alternate") for fmt in alternate_formats or [])
    for date_format, kind in formats:
        try:
            parsed = datetime.strptime(candidate, date_format)
            if "%H" not in date_format:
                return parsed.date(), kind
            return parsed, kind
        except ValueError:
            continue
    return None, "invalid"


def is_year(value: str) -> bool:
    """Return whether a string represents an integer year."""
    return bool(re.fullmatch(r"\d{4}", value.strip()))


def config_value(config: dict[str, Any], *path: str, default: Any = None) -> Any:
    """Read a nested mapping value without raising for absent optional keys."""
    value: Any = config
    for part in path:
        if not isinstance(value, dict) or part not in value:
            return default
        value = value[part]
    return value

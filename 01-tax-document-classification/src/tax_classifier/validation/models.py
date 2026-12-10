"""Typed value objects shared by validation modules."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


_SAFE_RECORD_ID = re.compile(r"^SYN-[0-9]{4}-[0-9]{6}$")


@dataclass(frozen=True)
class CheckResult:
    """Outcome of one validation rule."""

    rule_id: str
    description: str
    status: str
    severity: str
    affected_records: int = 0
    expected: Any = None
    observed: Any = None
    limitations: str = ""
    recommendation: str = ""
    mandatory: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return asdict(self)


@dataclass(frozen=True)
class ValidationIssue:
    """Sanitized finding; never stores a matched or raw field value."""

    issue_id: str
    rule_id: str
    origin: str
    severity: str
    description: str
    record_id: str = ""
    field: str = ""
    pii_type: str = ""

    def to_dict(self) -> dict[str, str]:
        """Return a report-safe representation."""
        return asdict(self)


@dataclass
class LoadedCsv:
    """CSV content retained as strings to preserve malformed source values."""

    path: Path
    fieldnames: list[str]
    rows: list[dict[str, str]]
    sha256: str = ""
    read_error: str = ""
    malformed_rows: list[int] | None = None
    raw_cells: list[tuple[int, str, str]] | None = None

    @property
    def readable(self) -> bool:
        """Whether the file was decoded and parsed without a fatal error."""
        return not self.read_error


def safe_record_id(row: dict[str, str]) -> str:
    """Expose only the documented synthetic expediente identifier in reports."""
    candidate = row.get("id_expedient", "")
    return candidate if _SAFE_RECORD_ID.fullmatch(candidate) else ""

"""Local-only privacy screening with redacted findings."""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable
from typing import Any

from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id

LOGGER = logging.getLogger(__name__)

_EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_DNI = re.compile(r"(?i)(?<![A-Z0-9])(\d{8})[- ]?([A-Z])(?![A-Z0-9])")
_NIE = re.compile(r"(?i)(?<![A-Z0-9])([XYZ])(\d{7})[- ]?([A-Z])(?![A-Z0-9])")
_ENTITY_NIF = re.compile(r"(?i)(?<![A-Z0-9])([ABCDEFGHJNPQRSUVW])(\d{7})([0-9A-J])(?![A-Z0-9])")
_IBAN = re.compile(r"(?i)(?<![A-Z0-9])([A-Z]{2}\d{2}(?:[\s-]?[A-Z0-9]){11,30})(?![A-Z0-9])")
_PHONE = re.compile(r"(?<!\w)(?:\+34[\s.-]?)?[6789]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}(?!\w)")
_PASSPORT = re.compile(r"(?i)(?<![A-Z0-9])[A-Z]{3}\d{6}(?![A-Z0-9])")
_SPANISH_PLATE = re.compile(r"(?i)(?<![A-Z0-9])\d{4}[BCDFGHJKLMNPRSTVWXYZ]{3}(?![A-Z0-9])")
_CATALOG_REFERENCE = re.compile(r"(?i)(?<![A-Z0-9])[0-9A-Z]{20}(?![A-Z0-9])")
_BANK_ACCOUNT_CONTEXT = re.compile(r"(?i)(?:cuenta|compte|CCC|cuenta bancaria)[^\d]{0,20}(\d{20})")
_ADDRESS_CONTEXT = re.compile(
    r"(?i)\b(?:domicilio particular|adreça particular|calle|carrer|avenida|avinguda|passeig|paseo)"
    r"\s+[A-ZÀ-ÖØ-öø-ÿ0-9][A-ZÀ-ÖØ-öø-ÿ0-9 .'-]{1,60}\s+\d{1,4}\b"
)
_NAME_CONTEXT = re.compile(
    r"(?i)\b(?:nombre completo|nom i cognoms|titular)\s*[:=]\s*"
    r"[A-ZÀ-ÖØ-öø-ÿ][a-zà-öø-ÿ'-]{1,30}\s+[A-ZÀ-ÖØ-öø-ÿ][a-zà-öø-ÿ'-]{1,30}"
)
_BIRTH_CONTEXT = re.compile(
    r"(?i)\b(?:fecha de nacimiento|data de naixement|nacido el|nascut el)\b"
    r".{0,30}\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b"
)
_HEALTH_CONTEXT = re.compile(
    r"(?i)\b(?:diagn[oò]stic|malaltia|enfermedad|medicaci[oó]n|medicaci[oó]|"
    r"historial m[eè]dic|informe m[eè]dic|discapacitat|discapacidad)\b"
)
_COORDINATE_CONTEXT = re.compile(
    r"(?i)\b(?:coordenades|coordenadas|latitud|longitud)\b.{0,60}"
    r"[-+]?\d{1,2}\.\d{3,}\s*[,;/]\s*[-+]?\d{1,3}\.\d{3,}"
)

_CHECK_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
_ENTITY_CONTROL_LETTERS = "JABCDEFGHI"
_SYNTHETIC_TOKENS = (
    re.compile(r"^SYN-\d{4}-\d{6}$"),
    re.compile(r"^REG-SYN-\d{6}$"),
    re.compile(r"^CONTR-SYN-\d{4}$"),
    re.compile(r"^REBUT-SYN-\d{6}$"),
    re.compile(r"^COMPTE-SYN-\d{4,6}$"),
    re.compile(r"^CAD-SYN-[A-Z0-9-]+$"),
    re.compile(r"^VEH-SYN-[A-Z0-9-]+$"),
)


def _mod97_valid(iban: str) -> bool:
    normalized = re.sub(r"[\s-]", "", iban).upper()
    if not 15 <= len(normalized) <= 34 or not normalized[:2].isalpha() or not normalized[2:4].isdigit():
        return False
    rearranged = normalized[4:] + normalized[:4]
    numeric = "".join(str(ord(char) - 55) if char.isalpha() else char for char in rearranged)
    remainder = 0
    for digit in numeric:
        remainder = (remainder * 10 + int(digit)) % 97
    return remainder == 1


def _spanish_account_checksum_valid(account: str) -> bool:
    if not re.fullmatch(r"\d{20}", account):
        return False
    weights = (1, 2, 4, 8, 5, 10, 9, 7, 3, 6)

    def control_digit(segment: str) -> str:
        total = sum(int(digit) * weight for digit, weight in zip(segment, weights))
        value = (11 - total % 11) % 11
        return "1" if value == 10 else str(value)

    first_control = control_digit("00" + account[:8])
    second_control = control_digit(account[10:])
    return account[8:10] == first_control + second_control


def _entity_nif_valid(leading: str, digits: str, control: str) -> bool:
    even_sum = sum(int(digits[index]) for index in (1, 3, 5))
    odd_sum = 0
    for index in (0, 2, 4, 6):
        doubled = int(digits[index]) * 2
        odd_sum += doubled // 10 + doubled % 10
    check_digit = str((10 - (even_sum + odd_sum) % 10) % 10)
    check_letter = _ENTITY_CONTROL_LETTERS[int(check_digit)]
    if leading in "PQRSNW":
        return control.upper() == check_letter
    if leading in "ABEH":
        return control == check_digit
    return control == check_digit or control.upper() == check_letter


def _contains_synthetic_marker(value: str, configured_patterns: list[str] | None = None) -> bool:
    candidate = value.strip()
    if configured_patterns is not None:
        return any(re.fullmatch(pattern, candidate, flags=re.IGNORECASE) for pattern in configured_patterns)
    return any(pattern.fullmatch(candidate) for pattern in _SYNTHETIC_TOKENS)


def detect_pii_types(value: str, synthetic_patterns: list[str] | None = None) -> list[str]:
    """Return detector labels only; never return or log matching substrings."""
    if not value or _contains_synthetic_marker(value, synthetic_patterns):
        return []
    findings: list[str] = []
    if _EMAIL.search(value):
        findings.append("email")
    if any(_CHECK_LETTERS[int(match.group(1)) % 23] == match.group(2).upper() for match in _DNI.finditer(value)):
        findings.append("dni")
    if any(
        _CHECK_LETTERS[int({"X": "0", "Y": "1", "Z": "2"}[match.group(1).upper()] + match.group(2)) % 23]
        == match.group(3).upper()
        for match in _NIE.finditer(value)
    ):
        findings.append("nie")
    if any(_entity_nif_valid(*match.groups()) for match in _ENTITY_NIF.finditer(value)):
        findings.append("entity_nif")
    if any(_mod97_valid(match.group(1)) for match in _IBAN.finditer(value)):
        findings.append("iban")
    if any(_spanish_account_checksum_valid(match.group(1)) for match in _BANK_ACCOUNT_CONTEXT.finditer(value)):
        findings.append("spanish_bank_account")
    if _PHONE.search(value):
        findings.append("phone")
    if _PASSPORT.search(value):
        findings.append("passport")
    if re.search(r"(?i)catastr(?:al|e)", value) and _CATALOG_REFERENCE.search(value):
        findings.append("cadastral_reference")
    if _SPANISH_PLATE.search(value):
        findings.append("vehicle_registration")
    if _ADDRESS_CONTEXT.search(value):
        findings.append("address")
    if _NAME_CONTEXT.search(value):
        findings.append("personal_name")
    if _BIRTH_CONTEXT.search(value):
        findings.append("birth_date")
    if _HEALTH_CONTEXT.search(value):
        findings.append("health_information")
    if _COORDINATE_CONTEXT.search(value):
        findings.append("coordinates")
    return findings


def scan_privacy(
    sources: Iterable[tuple[str, LoadedCsv]],
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Scan all fields of available raw and ground-truth CSVs locally."""
    detectors = config["privacy"]["detectors"]
    synthetic_patterns = config["privacy"].get("synthetic_markers", [])
    enabled_types = {
        "email": detectors.get("email", True),
        "dni": detectors.get("dni", True),
        "nie": detectors.get("nie", True),
        "entity_nif": detectors.get("entity_nif", True),
        "iban": detectors.get("iban", True),
        "spanish_bank_account": detectors.get("spanish_bank_account", True),
        "phone": detectors.get("phone", True),
        "passport": detectors.get("passport", True),
        "cadastral_reference": detectors.get("cadastral_reference", True),
        "vehicle_registration": detectors.get("vehicle_registration", True),
        "address": detectors.get("address_context", True),
        "coordinates": detectors.get("coordinate_context", True),
        "birth_date": detectors.get("birth_date_context", True),
        "health_information": detectors.get("health_context", True),
        "personal_name": detectors.get("personal_name_context", True),
    }
    issues: list[ValidationIssue] = []
    scanned_rows = 0
    available_sources = 0
    for source_name, dataset in sources:
        if not dataset.readable or not dataset.rows:
            continue
        available_sources += 1
        scanned_rows += len(dataset.rows)
        if dataset.raw_cells is None:
            cell_values = [
                (row_index, field, value)
                for row_index, row in enumerate(dataset.rows)
                for field, value in row.items()
            ]
        else:
            cell_values = dataset.raw_cells
        for row_index, field, raw_value in cell_values:
            row = dataset.rows[row_index] if row_index < len(dataset.rows) else {}
            for pii_type in detect_pii_types(raw_value, synthetic_patterns):
                if not enabled_types.get(pii_type, True):
                    continue
                severity = "CRITICAL" if pii_type in {
                    "dni", "nie", "entity_nif", "iban", "spanish_bank_account",
                    "personal_name", "address", "birth_date", "health_information",
                } else "ERROR"
                issues.append(ValidationIssue(
                    "",
                    f"PII_{pii_type.upper()}",
                    "UNEXPECTED_ERROR",
                    severity,
                    f"Possible {pii_type.replace('_', ' ')} detected in {source_name}; the value is redacted.",
                    record_id=safe_record_id(row),
                    field=field,
                    pii_type=pii_type,
                ))

    checks = [
        CheckResult(
            "PRIVACY_SCAN",
            "Scan every available raw and ground-truth field with local pattern and checksum detectors.",
            "NOT_EXECUTED" if not available_sources else ("FAIL" if issues else "REVIEW_REQUIRED"),
            "CRITICAL" if issues else "WARNING",
            affected_records=len({(issue.record_id, issue.field) for issue in issues}),
            expected="no confirmed personal-data findings",
            observed={"sources_scanned": available_sources, "records_scanned": scanned_rows, "findings": len(issues)},
            limitations=(
                "Pattern screening cannot reliably identify names, addresses, biography, or re-identification risk. "
                "No NLP/Presidio model is installed; human review remains required."
            ),
            recommendation="Block publication on any finding; review the source locally without copying matched values into reports.",
            mandatory=True,
        )
    ]
    LOGGER.info("Privacy scan completed for %d available sources; findings: %d.", available_sources, len(issues))
    return checks, issues

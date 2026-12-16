"""CSV loading and structural integrity checks."""

from __future__ import annotations

import csv
import hashlib
import logging
from collections import Counter
from pathlib import Path
from typing import Any

from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id
from .schema import split_labels

LOGGER = logging.getLogger(__name__)


def load_csv(path: Path, config: dict[str, Any]) -> tuple[LoadedCsv, list[CheckResult], list[ValidationIssue]]:
    """Load a CSV as strings and retain malformed row locations without values."""
    path = Path(path)
    if not path.is_file():
        loaded = LoadedCsv(path=path, fieldnames=[], rows=[], read_error="file not found")
        return loaded, [
            CheckResult(
                "CSV_READ", "Read the input CSV as UTF-8.", "NOT_EXECUTED", "ERROR",
                expected="readable file", observed="file not found",
                limitations="The dataset is not present at the configured path.",
                recommendation="Provide the synthetic raw CSV; do not generate or alter it during validation.",
                mandatory=True,
            )
        ], []

    try:
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if not content:
            loaded = LoadedCsv(path=path, fieldnames=[], rows=[], sha256=digest, read_error="empty file")
            return loaded, [
                CheckResult(
                    "CSV_READ", "Read the input CSV as UTF-8.", "NOT_EXECUTED", "ERROR",
                    expected="non-empty UTF-8 CSV", observed="empty file",
                    limitations="The path is a placeholder without records or a header.",
                    recommendation="Provide the existing dataset; validation does not generate or modify it.",
                    mandatory=True,
                )
            ], []
        text = content.decode(config["csv"].get("encoding", "utf-8-sig"))
        if not text:
            raise ValueError("empty file")
        reader = csv.reader(
            text.splitlines(keepends=True),
            delimiter=config["csv"].get("delimiter", ","),
            strict=True,
        )
        header = next(reader, None)
        if header is None:
            raise ValueError("missing header")
        rows: list[dict[str, str]] = []
        malformed_rows: list[int] = []
        raw_cells: list[tuple[int, str, str]] = []
        for line_number, values in enumerate(reader, start=2):
            if len(values) != len(header):
                malformed_rows.append(line_number)
            row_index = len(rows)
            for column_index, value in enumerate(values):
                field = (
                    header[column_index]
                    if column_index < len(header)
                    else f"extra_column_{column_index + 1}"
                )
                raw_cells.append((row_index, field, value))
            rows.append({
                field: values[index] if index < len(values) else ""
                for index, field in enumerate(header)
            })
        loaded = LoadedCsv(
            path=path,
            fieldnames=header,
            rows=rows,
            sha256=digest,
            malformed_rows=malformed_rows,
            raw_cells=raw_cells,
        )
    except (OSError, UnicodeDecodeError, csv.Error, ValueError) as error:
        LOGGER.warning("Unable to read CSV %s (%s).", path.name, type(error).__name__)
        loaded = LoadedCsv(
            path=path,
            fieldnames=[],
            rows=[],
            read_error=type(error).__name__,
        )
        return loaded, [
            CheckResult(
                "CSV_READ", "Read the input CSV as UTF-8.", "FAIL", "ERROR",
                expected="non-empty UTF-8 CSV", observed=loaded.read_error,
                recommendation="Correct the file encoding or CSV syntax without changing original records silently.",
                mandatory=True,
            )
        ], [
            ValidationIssue(
                issue_id="",
                rule_id="CSV_READ",
                origin="UNEXPECTED_ERROR",
                severity="ERROR",
                description="The configured CSV could not be decoded or parsed.",
            )
        ]

    checks = [
        CheckResult(
            "CSV_READ", "Read the input CSV as UTF-8.", "PASS", "INFO",
            expected="readable UTF-8 CSV", observed="readable",
            mandatory=True,
        )
    ]
    issues: list[ValidationIssue] = []
    expected_columns = config["csv"]["expected_columns"]
    duplicate_columns = sorted(name for name, count in Counter(loaded.fieldnames).items() if count > 1)
    checks.append(CheckResult(
        "SCHEMA_COLUMNS",
        "Check the exact documented columns and their order.",
        "PASS" if loaded.fieldnames == expected_columns else "FAIL",
        "ERROR",
        affected_records=1 if loaded.fieldnames != expected_columns else 0,
        expected=expected_columns,
        observed=loaded.fieldnames,
        recommendation="Restore the documented 40-column header; do not rename fields silently.",
        mandatory=True,
    ))
    checks.append(CheckResult(
        "DUPLICATE_COLUMNS",
        "Check that the CSV header has no duplicate names.",
        "FAIL" if duplicate_columns else "PASS",
        "ERROR" if duplicate_columns else "INFO",
        affected_records=len(duplicate_columns),
        expected=0,
        observed=len(duplicate_columns),
        recommendation="Remove duplicate header names after reviewing the source specification.",
    ))
    if duplicate_columns:
        issues.append(ValidationIssue(
            "", "DUPLICATE_COLUMNS", "UNEXPECTED_ERROR", "ERROR",
            "The CSV header contains duplicate column names.",
        ))

    expected_count = config["csv"]["expected_records"]
    count_matches = len(loaded.rows) == expected_count
    checks.append(CheckResult(
        "RECORD_COUNT",
        "Check the expected number of data records.",
        "PASS" if count_matches else "FAIL",
        "ERROR",
        affected_records=abs(len(loaded.rows) - expected_count),
        expected=expected_count,
        observed=len(loaded.rows),
        recommendation="Confirm the source file and its header; do not pad or truncate records automatically.",
        mandatory=True,
    ))

    malformed = loaded.malformed_rows or []
    checks.append(CheckResult(
        "CSV_ROW_WIDTH",
        "Check that each record has the same number of fields as the header.",
        "FAIL" if malformed else "PASS",
        "ERROR" if malformed else "INFO",
        affected_records=len(malformed),
        expected=0,
        observed=len(malformed),
        recommendation="Review malformed CSV rows in the source file; raw cell contents are not copied to reports.",
    ))
    for line_number in malformed:
        issues.append(ValidationIssue(
            "", "CSV_ROW_WIDTH", "UNEXPECTED_ERROR", "ERROR",
            f"CSV record number {line_number - 1} has an unexpected number of fields.",
        ))

    if any(field not in loaded.fieldnames for field in expected_columns):
        checks.append(CheckResult(
            "ROW_VALIDATION", "Run row-level rules that depend on the complete schema.",
            "NOT_EXECUTED", "ERROR", expected="complete schema",
            observed="one or more required columns are absent",
            limitations="Row-level checks are unsafe when the source schema is incomplete.",
            mandatory=True,
        ))
        return loaded, checks, issues

    checks.append(CheckResult(
        "ROW_VALIDATION", "Run row-level rules that depend on the complete schema.",
        "PASS", "INFO", expected="complete schema", observed="complete schema",
        mandatory=True,
    ))
    return loaded, checks, issues


def validate_identifiers(
    dataset: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Check primary key uniqueness, required identifiers, and references."""
    if not dataset.rows or "id_expedient" not in dataset.fieldnames:
        return [CheckResult(
            "ID_UNIQUENESS", "Check synthetic primary identifiers and related references.",
            "NOT_EXECUTED", "ERROR", expected="unique id_expedient",
            observed="no parseable data rows or identifier column",
            mandatory=True,
        )], []

    issues: list[ValidationIssue] = []
    ids = [row.get("id_expedient", "").strip() for row in dataset.rows]
    duplicates = {value for value, count in Counter(ids).items() if value and count > 1}
    empty_ids = [row for row in dataset.rows if not row.get("id_expedient", "").strip()]
    for row in dataset.rows:
        value = row.get("id_expedient", "").strip()
        if not value or value in duplicates:
            issues.append(ValidationIssue(
                "", "ID_UNIQUENESS", "UNEXPECTED_ERROR", "ERROR",
                "A primary expediente identifier is empty or duplicated.",
                record_id=safe_record_id(row),
                field="id_expedient",
            ))
    known_ids = set(ids) - {""}
    orphaned = [
        row for row in dataset.rows
        if row.get("id_expedient_relacionat", "").strip()
        and row["id_expedient_relacionat"].strip() not in known_ids
    ]
    for row in orphaned:
        issues.append(ValidationIssue(
            "", "RELATED_ID_INTEGRITY", "UNEXPECTED_ERROR", "ERROR",
            "A related expediente identifier does not resolve within the dataset.",
            record_id=safe_record_id(row),
            field="id_expedient_relacionat",
        ))
    checks = [
        CheckResult(
            "ID_UNIQUENESS", "Check synthetic primary identifiers are present and unique.",
            "FAIL" if duplicates or empty_ids else "PASS", "ERROR",
            affected_records=len(duplicates) + len(empty_ids),
            expected=f"{config['csv']['expected_records']} unique non-empty identifiers",
            observed={"duplicate_values": len(duplicates), "empty_records": len(empty_ids)},
            recommendation="Use unique synthetic identifiers; reports intentionally omit unsafe identifier values.",
            mandatory=True,
        ),
        CheckResult(
            "RELATED_ID_INTEGRITY", "Check related expediente references resolve to a primary identifier.",
            "FAIL" if orphaned else "PASS", "ERROR" if orphaned else "INFO",
            affected_records=len(orphaned), expected="all non-empty references resolve",
            observed=len(orphaned), recommendation="Resolve references or document the intentional exception.",
        ),
    ]
    return checks, issues


def validate_required_values(
    dataset: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Check required cells while respecting documented intentional omissions."""
    if not dataset.rows:
        return [CheckResult(
            "REQUIRED_VALUES", "Check required fields and declared missing-value anomalies.",
            "NOT_EXECUTED", "ERROR", expected="required cells populated",
            observed="no parseable records", mandatory=True,
        )], []
    error_field = "tipus_error"
    missing_error = config["administrative_rules"]["missing_value_error_type"]
    allowed_missing = set(config["csv"]["intentional_missing_fields"])
    required = config["csv"]["required_fields"]
    issues: list[ValidationIssue] = []
    unexpected_missing = 0
    expected_missing = 0

    for row in dataset.rows:
        declared = missing_error in split_labels(
            row.get(error_field, ""),
            config["categories"]["secondary_separator"],
        )
        for field in required:
            if row.get(field, "").strip():
                continue
            if declared and field in allowed_missing:
                expected_missing += 1
                issues.append(ValidationIssue(
                    "", "EXPECTED_MISSING_VALUE", "EXPECTED_ERROR", "WARNING",
                    "A required value is blank and the row declares the configured missing-value anomaly.",
                    record_id=safe_record_id(row), field=field,
                ))
            else:
                unexpected_missing += 1
                issues.append(ValidationIssue(
                    "", "REQUIRED_VALUE_MISSING", "UNEXPECTED_ERROR", "ERROR",
                    "A required value is blank without sufficient evidence of a declared anomaly.",
                    record_id=safe_record_id(row), field=field,
                ))
    checks = [
        CheckResult(
            "REQUIRED_VALUES", "Check required fields and declared missing-value anomalies.",
            "FAIL" if unexpected_missing else "PASS", "ERROR" if unexpected_missing else "INFO",
            affected_records=unexpected_missing, expected="no undeclared required-value omissions",
            observed={"expected_anomalies": expected_missing, "unexpected_omissions": unexpected_missing},
            recommendation="Review missing fields; do not impute or edit source records during validation.",
            mandatory=True,
        )
    ]
    return checks, issues


def validate_field_values(
    dataset: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Validate configured categorical and integer values without coercing source cells."""
    if not dataset.rows:
        return [CheckResult(
            "FIELD_VALUES",
            "Check configured categorical and integer values.",
            "NOT_EXECUTED",
            "ERROR",
            expected="values conform to configured types and vocabularies",
            observed="no parseable records",
            mandatory=True,
        )], []

    csv_config = config["csv"]
    intentional_missing = set(csv_config["intentional_missing_fields"])
    missing_error_type = config["administrative_rules"]["missing_value_error_type"]
    secondary_separator = config["categories"]["secondary_separator"]
    invalid_values = 0
    issues: list[ValidationIssue] = []

    def report(row: dict[str, str], field: str, reason: str) -> None:
        nonlocal invalid_values
        invalid_values += 1
        issues.append(ValidationIssue(
            "",
            "FIELD_VALUE_INVALID",
            "UNEXPECTED_ERROR",
            "ERROR",
            reason,
            record_id=safe_record_id(row),
            field=field,
        ))

    for row in dataset.rows:
        declared_missing = missing_error_type in split_labels(
            row.get("tipus_error", ""),
            secondary_separator,
        )
        for field, permitted in config.get("categorical_values", {}).items():
            value = row.get(field, "").strip()
            if not value:
                if field in intentional_missing and declared_missing:
                    continue
                if field in csv_config["legitimate_optional_fields"]:
                    continue
                report(row, field, "A configured categorical value is blank without an allowed omission.")
            elif value not in permitted:
                report(row, field, "A configured categorical value is outside its allowed vocabulary.")
        for field in csv_config["fields"]["integer"]:
            value = row.get(field, "").strip()
            if not value:
                if field in csv_config["legitimate_optional_fields"]:
                    continue
                if field in intentional_missing and declared_missing:
                    continue
                report(row, field, "A configured integer value is blank without an allowed omission.")
            elif not (value.isascii() and value.isdecimal()):
                report(row, field, "A configured integer value is not a non-negative decimal integer.")
        for field in csv_config["fields"]["decimal"]:
            value = row.get(field, "").strip()
            if value:
                continue
            if field in intentional_missing and declared_missing:
                continue
            if field in csv_config["legitimate_optional_fields"]:
                continue
            report(row, field, "A configured monetary value is blank without an allowed omission.")

    return [CheckResult(
        "FIELD_VALUES",
        "Check configured categorical vocabularies and integer formats.",
        "FAIL" if invalid_values else "PASS",
        "ERROR" if invalid_values else "INFO",
        affected_records=invalid_values,
        expected="configured vocabularies and integer strings",
        observed=invalid_values,
        recommendation="Review the affected cells; source values are retained as strings and never coerced silently.",
        mandatory=True,
    )], issues

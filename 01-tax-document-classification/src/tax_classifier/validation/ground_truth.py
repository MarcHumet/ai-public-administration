"""Ground-truth correspondence and source-alteration audit."""

from __future__ import annotations

from collections import Counter
from typing import Any

from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id


def validate_ground_truth(
    source: LoadedCsv,
    ground_truth: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Compare raw and clean rows by synthetic ID, never by row position."""
    if not source.rows or not ground_truth.rows:
        return [
            CheckResult(
                "GROUND_TRUTH",
                "Compare raw records with the clean reference by id_expedient.",
                "NOT_EXECUTED",
                "ERROR",
                expected="one complete ground-truth row per raw record",
                observed=(
                    "raw dataset unavailable" if not source.rows
                    else "ground-truth file missing or empty"
                ),
                limitations="No correspondence or alteration claim can be made without both datasets.",
                recommendation="Provide the clean ground truth with shared unique identifiers; do not infer it from raw rows.",
                mandatory=True,
            )
        ], []

    gt_config = config["ground_truth"]
    id_field = gt_config["id_field"]
    category_field = gt_config["category_field"]
    raw_ids = [row.get(id_field, "").strip() for row in source.rows]
    gt_ids = [row.get(id_field, "").strip() for row in ground_truth.rows]
    raw_counts = Counter(raw_ids)
    gt_counts = Counter(gt_ids)
    raw_duplicates = {value for value, count in raw_counts.items() if value and count > 1}
    gt_duplicates = {value for value, count in gt_counts.items() if value and count > 1}
    raw_map = {row.get(id_field, "").strip(): row for row in source.rows if row.get(id_field, "").strip()}
    gt_map = {row.get(id_field, "").strip(): row for row in ground_truth.rows if row.get(id_field, "").strip()}
    raw_only = set(raw_map) - set(gt_map)
    gt_only = set(gt_map) - set(raw_map)
    allowed_control = set(gt_config["control_metadata_fields"])
    change_rules = gt_config["allowed_changed_fields"]

    issues: list[ValidationIssue] = []
    category_mismatches = 0
    unexplained_changes = 0
    clean_changes = 0
    verified_changes = 0
    for record_id in sorted(set(raw_map) & set(gt_map)):
        raw_row, gt_row = raw_map[record_id], gt_map[record_id]
        declared = set(raw_row.get("tipus_error", "").split("; "))
        if raw_row.get(category_field, "") != gt_row.get(category_field, ""):
            category_mismatches += 1
            issues.append(ValidationIssue(
                "", "GROUND_TRUTH_CATEGORY_MISMATCH", "UNEXPECTED_ERROR", "ERROR",
                "The primary reference category differs between raw data and ground truth.",
                record_id=safe_record_id(raw_row), field=category_field,
            ))
        allowed_changed = set(allowed_control)
        for error_type in declared:
            allowed_changed.update(change_rules.get(error_type, []))
        differing_fields = [
            field for field in set(raw_row) | set(gt_row)
            if raw_row.get(field, "") != gt_row.get(field, "")
        ]
        substantive_changes = [field for field in differing_fields if field not in allowed_control]
        if not declared and substantive_changes:
            clean_changes += 1
        for field in substantive_changes:
            if field in allowed_changed:
                verified_changes += 1
                issues.append(ValidationIssue(
                    "", "GROUND_TRUTH_EXPECTED_CHANGE", "EXPECTED_ERROR", "INFO",
                    "A field differs in a way allowed by the row's declared error types.",
                    record_id=safe_record_id(raw_row), field=field,
                ))
            else:
                unexplained_changes += 1
                issues.append(ValidationIssue(
                    "", "GROUND_TRUTH_UNEXPLAINED_CHANGE", "UNEXPECTED_ERROR", "ERROR",
                    "A source/ground-truth difference is not covered by the configured error mapping.",
                    record_id=safe_record_id(raw_row), field=field,
                ))

    identifier_issues = len(raw_duplicates) + len(gt_duplicates) + len(raw_only) + len(gt_only)
    if identifier_issues:
        issues.append(ValidationIssue(
            "", "GROUND_TRUTH_ID_COVERAGE", "UNEXPECTED_ERROR", "ERROR",
            "Ground-truth identifiers are duplicated or do not correspond one-to-one with raw records.",
            field=id_field,
        ))
    checks = [
        CheckResult(
            "GROUND_TRUTH",
            "Check one-to-one ID coverage, schema compatibility, labels, and allowed source alterations.",
            "FAIL" if identifier_issues or category_mismatches or unexplained_changes else "PASS",
            "ERROR" if identifier_issues or category_mismatches or unexplained_changes else "INFO",
            affected_records=identifier_issues + category_mismatches + unexplained_changes,
            expected="same unique IDs and unchanged reference categories",
            observed={
                "raw_records": len(source.rows),
                "ground_truth_records": len(ground_truth.rows),
                "raw_only_ids": len(raw_only),
                "ground_truth_only_ids": len(gt_only),
                "duplicate_raw_ids": len(raw_duplicates),
                "duplicate_ground_truth_ids": len(gt_duplicates),
                "category_mismatches": category_mismatches,
                "unexplained_field_changes": unexplained_changes,
                "verified_allowed_field_changes": verified_changes,
                "clean_records_with_substantive_changes": clean_changes,
            },
            limitations="Field allow-lists document expected alteration scope, not the semantic correctness of each clean value.",
            recommendation="Review every unexplained difference against the generation record; never repair the raw CSV from ground truth.",
            mandatory=True,
        ),
        CheckResult(
            "GROUND_TRUTH_SCHEMA",
            "Check the ground truth uses the same documented data columns.",
            "PASS" if ground_truth.fieldnames == source.fieldnames else "FAIL",
            "ERROR" if ground_truth.fieldnames != source.fieldnames else "INFO",
            affected_records=0 if ground_truth.fieldnames == source.fieldnames else 1,
            expected=source.fieldnames,
            observed=ground_truth.fieldnames,
            recommendation="Retain the shared schema and synthetic identifier needed for comparison.",
            mandatory=True,
        ),
    ]
    return checks, issues

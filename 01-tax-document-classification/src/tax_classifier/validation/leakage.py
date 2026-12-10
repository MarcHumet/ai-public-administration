"""Partition integrity and train/validation/test leakage checks."""

from __future__ import annotations

import csv
import hashlib
import logging
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - exercised only in minimal installations
    fuzz = None

from .duplicates import normalize_text
from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id

LOGGER = logging.getLogger(__name__)


def _read_partition(path: Path, encoding: str, delimiter: str) -> LoadedCsv:
    """Read one partition as strings without requiring all source metadata columns."""
    path = Path(path)
    if not path.is_file():
        return LoadedCsv(path=path, fieldnames=[], rows=[], read_error="file not found")
    try:
        raw = path.read_bytes()
        text = raw.decode(encoding)
        if not text:
            return LoadedCsv(path=path, fieldnames=[], rows=[], sha256=hashlib.sha256(raw).hexdigest(),
                             read_error="empty file")
        reader = csv.reader(text.splitlines(keepends=True), delimiter=delimiter, strict=True)
        fields = next(reader, None)
        if not fields:
            return LoadedCsv(path=path, fieldnames=[], rows=[], read_error="missing header")
        rows = []
        malformed = []
        for line_number, values in enumerate(reader, start=2):
            if len(values) != len(fields):
                malformed.append(line_number)
            rows.append({field: values[index] if index < len(values) else "" for index, field in enumerate(fields)})
        return LoadedCsv(
            path=path,
            fieldnames=fields,
            rows=rows,
            sha256=hashlib.sha256(raw).hexdigest(),
            malformed_rows=malformed,
        )
    except (OSError, UnicodeDecodeError, csv.Error):
        LOGGER.warning("Unable to read partition %s.", path.name)
        return LoadedCsv(path=path, fieldnames=[], rows=[], read_error="unreadable CSV")


def validate_feature_policy(config: dict[str, Any], actual_predictors: list[str] | None = None) -> list[CheckResult]:
    """Check the documented input allow-list against known leakage fields."""
    partitions = config["partitions"]
    allowed = set(partitions["allowed_predictors"])
    forbidden = set(partitions["forbidden_predictors"])
    available = set(partitions["metadata_available_at_receipt"])
    overlap = sorted(allowed & forbidden)
    unavailable = sorted(allowed - available)
    invalid_policy = overlap + unavailable
    checks = [
        CheckResult(
            "FEATURE_ALLOWLIST",
            "Check the configured initial predictor allow-list against leakage and availability rules.",
            "FAIL" if invalid_policy else "PASS",
            "ERROR" if invalid_policy else "INFO",
            affected_records=len(invalid_policy),
            expected="allowed predictors are available at receipt and not forbidden",
            observed={"overlap_with_forbidden": overlap, "unavailable_at_receipt": unavailable},
            recommendation="Use text_original and optionally assumpte as the initial feature policy.",
            mandatory=True,
        )
    ]
    if actual_predictors is None:
        checks.append(CheckResult(
            "ACTUAL_MODEL_FEATURES",
            "Check the actual model configuration for post-receipt or label leakage.",
            "NOT_EXECUTED",
            "WARNING",
            expected="configured model predictor list",
            observed="model configuration is empty or unavailable",
            limitations="An allow-list policy does not prove which fields a future training pipeline will use.",
            recommendation="Validate the concrete model feature list before training.",
            mandatory=True,
        ))
    else:
        forbidden_used = sorted(set(actual_predictors) & forbidden)
        unknown = sorted(set(actual_predictors) - available)
        failing = sorted(set(forbidden_used) | set(unknown))
        checks.append(CheckResult(
            "ACTUAL_MODEL_FEATURES",
            "Check configured model predictors against leakage and receipt-time availability.",
            "FAIL" if failing else "PASS",
            "ERROR" if failing else "INFO",
            affected_records=len(failing),
            expected="all predictors are available at receipt and not forbidden",
            observed={"forbidden_predictors": forbidden_used, "unknown_or_late_fields": unknown},
            recommendation="Remove labels, resolution fields, generator metadata, and post-receipt fields.",
            mandatory=True,
        ))
    return checks


def validate_partitions(
    source: LoadedCsv,
    split_paths: dict[str, Path],
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Validate split coverage and prevent identifiers, groups, or text crossing splits."""
    if not source.rows:
        return [
            CheckResult(
                "PARTITION_LEAKAGE",
                "Check train/validation/test coverage and cross-partition leakage.",
                "NOT_EXECUTED",
                "ERROR",
                expected="train, validation, and test partitions cover the raw dataset",
                observed="raw dataset is unavailable",
                limitations="No partition claim can be made without source records and split files.",
                recommendation="Provide the existing partition files; this validator does not create splits.",
                mandatory=True,
            )
        ] + validate_feature_policy(config), []

    csv_config = config["csv"]
    splits = {
        name: _read_partition(path, csv_config.get("encoding", "utf-8-sig"), csv_config.get("delimiter", ","))
        for name, path in split_paths.items()
    }
    required_fields = {
        "id_expedient",
        "categoria_real",
        "grup_plantilla",
        "text_original",
        "id_expedient_relacionat",
    }
    incomplete = {
        name: {
            "missing_fields": sorted(required_fields - set(split.fieldnames)),
            "malformed_records": len(split.malformed_rows or []),
        }
        for name, split in splits.items()
        if split.read_error
        or not split.rows
        or required_fields - set(split.fieldnames)
        or split.malformed_rows
    }
    unavailable = sorted(incomplete)
    if unavailable:
        checks = [
            CheckResult(
                "PARTITION_FILES",
                "Read each existing partition file as UTF-8 CSV.",
                "NOT_EXECUTED",
                "ERROR",
                expected=list(config["partitions"]["expected_counts"]),
                observed={"unavailable_or_incomplete": incomplete},
                limitations="Partition leakage checks require all three non-empty split files.",
                recommendation="Provide train, validation, and test files; do not generate them in this branch.",
                mandatory=True,
            ),
            CheckResult(
                "PARTITION_LEAKAGE",
                "Check train/validation/test coverage and cross-partition leakage.",
                "NOT_EXECUTED",
                "ERROR",
                expected="all required split integrity rules executed",
                observed="one or more partition files are unavailable",
                mandatory=True,
            ),
        ]
        return checks + validate_feature_policy(config), []

    issues: list[ValidationIssue] = []
    expected_counts = config["partitions"]["expected_counts"]
    expected_per_category = config["partitions"]["expected_per_category"]
    id_field = "id_expedient"
    label_field = "categoria_real"
    split_ids: dict[str, set[str]] = {}
    owner_by_id: dict[str, str] = {}
    for name, split in splits.items():
        split_ids[name] = {row.get(id_field, "").strip() for row in split.rows if row.get(id_field, "").strip()}
        for row in split.rows:
            value = row.get(id_field, "").strip()
            if value:
                owner_by_id.setdefault(value, name)

    duplicate_ids = {
        identifier
        for split in splits.values()
        for identifier, count in Counter(row.get(id_field, "") for row in split.rows).items()
        if identifier and count > 1
    }
    empty_ids = sum(
        not row.get(id_field, "").strip()
        for split in splits.values()
        for row in split.rows
    )
    cross_ids = set()
    for left_index, left_name in enumerate(splits):
        for right_name in list(splits)[left_index + 1:]:
            cross_ids.update(split_ids[left_name] & split_ids[right_name])
    source_ids = {row.get(id_field, "").strip() for row in source.rows if row.get(id_field, "").strip()}
    split_union = set().union(*split_ids.values())
    uncovered = source_ids - split_union
    unknown_ids = split_union - source_ids
    coverage_ok = not uncovered and not unknown_ids and not duplicate_ids and not cross_ids and not empty_ids

    count_issues = []
    for name, split in splits.items():
        if len(split.rows) != int(expected_counts[name]):
            count_issues.append(name)
    distribution_issues = []
    for name, split in splits.items():
        counts = Counter(row.get(label_field, "") for row in split.rows)
        if any(counts.get(category, 0) != int(expected_per_category[name])
               for category in config["categories"]["expected_counts"]):
            distribution_issues.append(name)

    groups_by_partition: dict[str, set[str]] = {
        name: {row.get("grup_plantilla", "").strip() for row in split.rows if row.get("grup_plantilla", "").strip()}
        for name, split in splits.items()
    }
    cross_groups = set()
    names = list(groups_by_partition)
    for left_index, left_name in enumerate(names):
        for right_name in names[left_index + 1:]:
            cross_groups.update(groups_by_partition[left_name] & groups_by_partition[right_name])

    normalized_text_by_split: dict[str, dict[str, list[dict[str, str]]]] = {}
    text_owners: dict[str, set[str]] = defaultdict(set)
    for name, split in splits.items():
        normalized_text_by_split[name] = defaultdict(list)
        for row in split.rows:
            text = normalize_text(row.get("text_original", ""))
            if text:
                normalized_text_by_split[name][text].append(row)
                text_owners[text].add(name)
    cross_exact_texts = {text for text, owners in text_owners.items() if len(owners) > 1}

    fuzzy_pairs = 0
    threshold = float(config["duplicates"]["similarity_threshold"])
    if fuzz is not None:
        partition_items = [
            (name, row, normalize_text(row.get("text_original", "")))
            for name, split in splits.items()
            for row in split.rows
        ]
        for index, (left_name, left_row, left_text) in enumerate(partition_items):
            if not left_text:
                continue
            for right_name, _, right_text in partition_items[index + 1:]:
                if left_name == right_name or not right_text or left_text == right_text:
                    continue
                if fuzz.ratio(left_text, right_text) >= threshold:
                    fuzzy_pairs += 1
                    issues.append(ValidationIssue(
                        "", "CROSS_PARTITION_NEAR_DUPLICATE", "UNEXPECTED_ERROR", "ERROR",
                        "Highly similar text appears in different partitions.",
                        record_id=safe_record_id(left_row), field="text_original",
                    ))

    related_cross = []
    for row in source.rows:
        current_id = row.get(id_field, "").strip()
        related_id = row.get("id_expedient_relacionat", "").strip()
        if related_id in owner_by_id and current_id in owner_by_id:
            if owner_by_id[related_id] != owner_by_id[current_id]:
                related_cross.append(row)
                issues.append(ValidationIssue(
                    "", "RELATED_CASE_CROSSES_PARTITIONS", "UNEXPECTED_ERROR", "ERROR",
                    "Related expedientes are assigned to different partitions.",
                    record_id=safe_record_id(row), field="id_expedient_relacionat",
                ))

    leak_count = len(cross_ids) + len(cross_groups) + len(cross_exact_texts) + fuzzy_pairs + len(related_cross)
    for text in cross_exact_texts:
        for name in splits:
            for row in normalized_text_by_split[name].get(text, []):
                issues.append(ValidationIssue(
                    "", "CROSS_PARTITION_EXACT_TEXT", "UNEXPECTED_ERROR", "ERROR",
                    "Exact normalized document text appears in multiple partitions.",
                    record_id=safe_record_id(row), field="text_original",
                ))
    checks = [
        CheckResult(
            "PARTITION_COVERAGE",
            "Check expected partition sizes and complete one-time coverage of source identifiers.",
            "FAIL" if count_issues or not coverage_ok or unknown_ids else "PASS",
            "ERROR" if count_issues or not coverage_ok or unknown_ids else "INFO",
            affected_records=(
                len(count_issues) + len(uncovered) + len(unknown_ids)
                + len(duplicate_ids) + len(cross_ids) + empty_ids
            ),
            expected={"sizes": expected_counts, "coverage": "each source ID appears exactly once"},
            observed={"sizes_off": count_issues, "uncovered": len(uncovered), "unknown": len(unknown_ids),
                      "duplicate_ids": len(duplicate_ids), "cross_split_ids": len(cross_ids),
                      "empty_ids": empty_ids},
            recommendation="Assign each source record to exactly one configured partition.",
            mandatory=True,
        ),
        CheckResult(
            "PARTITION_CATEGORY_DISTRIBUTION",
            "Check stratified category counts within each partition.",
            "FAIL" if distribution_issues else "PASS",
            "ERROR" if distribution_issues else "INFO",
            affected_records=len(distribution_issues),
            expected=expected_per_category,
            observed={name: dict(Counter(row.get(label_field, "") for row in split.rows))
                      for name, split in splits.items()},
            recommendation="Reconcile partitions with reference labels; do not resplit automatically.",
            mandatory=True,
        ),
        CheckResult(
            "TEMPLATE_GROUP_LEAKAGE",
            "Ensure template groups do not cross partition boundaries.",
            "FAIL" if cross_groups else "PASS",
            "ERROR" if cross_groups else "INFO",
            affected_records=len(cross_groups),
            expected="no shared grup_plantilla across partitions",
            observed=len(cross_groups),
            recommendation="Keep all variants of a template within one partition.",
            mandatory=True,
        ),
        CheckResult(
            "TEXT_LEAKAGE",
            "Check normalized exact document text across partitions.",
            "FAIL" if cross_exact_texts else "PASS",
            "ERROR" if cross_exact_texts else "INFO",
            affected_records=len(cross_exact_texts),
            expected="no normalized exact text matches across partitions",
            observed={"exact_texts": len(cross_exact_texts)},
            limitations="Approximate lexical similarity can flag common administrative text.",
            recommendation="Review detected text pairs and group related templates before model evaluation.",
            mandatory=True,
        ),
        CheckResult(
            "APPROXIMATE_TEXT_LEAKAGE",
            "Check cross-partition near-duplicate text using RapidFuzz.",
            "NOT_EXECUTED" if fuzz is None else ("FAIL" if fuzzy_pairs else "PASS"),
            "WARNING" if fuzz is None else ("ERROR" if fuzzy_pairs else "INFO"),
            affected_records=fuzzy_pairs,
            expected=f"no cross-partition pairs at similarity >= {threshold}",
            observed="RapidFuzz unavailable" if fuzz is None else fuzzy_pairs,
            limitations="Lexical similarity can flag legitimate shared administrative wording.",
            recommendation="Install the declared RapidFuzz dependency or review the detected pairs.",
            mandatory=True,
        ),
        CheckResult(
            "RELATED_PARTITION_INTEGRITY",
            "Keep related expediente records in the same partition.",
            "FAIL" if related_cross else "PASS",
            "ERROR" if related_cross else "INFO",
            affected_records=len(related_cross),
            expected="related IDs in one partition",
            observed=len(related_cross),
            recommendation="Assign connected records as one group.",
            mandatory=True,
        ),
        CheckResult(
            "PARTITION_LEAKAGE",
            "Aggregate identifier, template, exact-text, near-text, and relationship leakage checks.",
            "FAIL" if leak_count or count_issues or distribution_issues
            else "REVIEW_REQUIRED" if fuzz is None else "PASS",
            "ERROR" if leak_count or count_issues or distribution_issues
            else "WARNING" if fuzz is None else "INFO",
            affected_records=leak_count,
            expected="no cross-partition overlap or leakage",
            observed=leak_count,
            recommendation="Resolve leakage before using partitions for model evaluation.",
            mandatory=True,
        ),
    ]
    return checks + validate_feature_policy(config), issues

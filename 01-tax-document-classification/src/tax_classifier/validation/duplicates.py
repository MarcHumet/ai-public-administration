"""Exact and approximate duplicate screening without modifying source text."""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import defaultdict
from typing import Any

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - exercised only in minimal installations
    fuzz = None

from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id

LOGGER = logging.getLogger(__name__)


def normalize_text(value: str, casefold: bool = True) -> str:
    """Normalize text for comparison only; the original row remains untouched."""
    normalized = unicodedata.normalize("NFKC", value)
    if casefold:
        normalized = normalized.casefold()
    normalized = unicodedata.normalize("NFKD", normalized)
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"\W+", " ", normalized, flags=re.UNICODE).strip()


def validate_duplicates(
    dataset: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue], dict[str, set[int]]]:
    """Find exact record, exact text, and high-similarity text groups."""
    evidence: dict[str, set[int]] = {"DUPLICATS_QUASI_DUPLICATS": set()}
    if not dataset.rows or "text_original" not in dataset.fieldnames:
        return [CheckResult(
            "DUPLICATES", "Check duplicate records and document text.",
            "NOT_EXECUTED", "WARNING", expected="available text and rows",
            observed="no parseable rows or text field",
            limitations="Duplicate detection requires source records.",
        )], [], evidence

    record_groups: dict[tuple[tuple[str, str], ...], list[int]] = defaultdict(list)
    text_groups: dict[str, list[int]] = defaultdict(list)
    normalized_texts: list[str] = []
    casefold = bool(config["duplicates"].get("normalization_casefold", True))
    for index, row in enumerate(dataset.rows):
        record_key = tuple(sorted((key, value) for key, value in row.items()))
        record_groups[record_key].append(index)
        normalized = normalize_text(row.get("text_original", ""), casefold=casefold)
        normalized_texts.append(normalized)
        if normalized:
            text_groups[normalized].append(index)

    exact_record_groups = [group for group in record_groups.values() if len(group) > 1]
    exact_text_groups = [group for group in text_groups.values() if len(group) > 1]
    template_groups: dict[str, list[int]] = defaultdict(list)
    if "grup_plantilla" in dataset.fieldnames:
        for index, row in enumerate(dataset.rows):
            template = row.get("grup_plantilla", "").strip()
            if template:
                template_groups[template].append(index)
    issues: list[ValidationIssue] = []
    duplicate_type = "DUPLICATS_QUASI_DUPLICATS"
    for group in exact_text_groups:
        is_declared = all(
            duplicate_type in dataset.rows[index].get("tipus_error", "").split("; ")
            for index in group
        )
        evidence[duplicate_type].update(group)
        for index in group:
            row = dataset.rows[index]
            issues.append(ValidationIssue(
                "",
                "EXACT_TEXT_DUPLICATE",
                "EXPECTED_ERROR" if is_declared else "UNEXPECTED_ERROR",
                "INFO" if is_declared else "WARNING",
                "Normalized document text matches another record; source text is not included in this report.",
                record_id=safe_record_id(row),
                field="text_original",
            ))

    duplicate_settings = config["duplicates"]
    threshold = float(duplicate_settings["similarity_threshold"])
    min_length = int(duplicate_settings["minimum_text_characters"])
    near_pairs: list[tuple[int, int, float]] = []
    if fuzz is not None:
        eligible = [
            index for index, text in enumerate(normalized_texts)
            if len(text) >= min_length
        ]
        for position, left_index in enumerate(eligible):
            for right_index in eligible[position + 1:]:
                if normalized_texts[left_index] == normalized_texts[right_index]:
                    continue
                score = float(fuzz.ratio(normalized_texts[left_index], normalized_texts[right_index]))
                if score >= threshold:
                    near_pairs.append((left_index, right_index, score))
                    evidence[duplicate_type].update((left_index, right_index))
                    left, right = dataset.rows[left_index], dataset.rows[right_index]
                    declared = all(
                        duplicate_type in row.get("tipus_error", "").split("; ")
                        for row in (left, right)
                    )
                    same_template = (
                        left.get("grup_plantilla", "")
                        and left.get("grup_plantilla") == right.get("grup_plantilla", "")
                    )
                    origin = "EXPECTED_ERROR" if declared else "UNVERIFIED_ERROR" if same_template else "UNEXPECTED_ERROR"
                    severity = "INFO" if declared else "WARNING"
                    issues.append(ValidationIssue(
                        "",
                        "APPROXIMATE_TEXT_DUPLICATE",
                        origin,
                        severity,
                        "Document texts exceed the configured similarity threshold; human review is needed.",
                        record_id=safe_record_id(left),
                        field="text_original",
                    ))
    LOGGER.info(
        "Duplicate scan found %d exact text groups and %d approximate pairs.",
        len(exact_text_groups),
        len(near_pairs),
    )
    exact_text_records = sum(len(group) for group in exact_text_groups)
    exact_matches = (
        len(exact_text_groups) == int(duplicate_settings["expected_exact_duplicate_groups"])
        and exact_text_records == int(duplicate_settings["expected_duplicate_rows"])
    )
    checks = [
        CheckResult(
            "TEMPLATE_GROUPING",
            "Group records by grup_plantilla for duplicate review.",
            "NOT_EXECUTED" if "grup_plantilla" not in dataset.fieldnames
            else "WARNING" if not template_groups else "PASS",
            "WARNING" if not template_groups else "INFO",
            affected_records=sum(len(group) for group in template_groups.values() if len(group) > 1),
            expected="available template identifiers grouped for comparison",
            observed={
                "groups": len(template_groups),
                "repeated_groups": sum(len(group) > 1 for group in template_groups.values()),
                "records_grouped": sum(len(group) for group in template_groups.values()),
            },
            limitations="A shared template is evidence of related wording, not proof of duplicate content.",
            recommendation="Use template groups to interpret exact and approximate similarity findings.",
        ),
        CheckResult(
            "EXACT_RECORD_DUPLICATES",
            "Check exact duplicate rows across all columns.",
            "FAIL" if exact_record_groups else "PASS",
            "ERROR" if exact_record_groups else "INFO",
            affected_records=sum(len(group) for group in exact_record_groups),
            expected=0,
            observed=len(exact_record_groups),
            recommendation="Review duplicate records and preserve original rows for audit.",
        ),
        CheckResult(
            "EXACT_TEXT_DUPLICATES",
            "Check exact normalized text duplicates with distinct record identifiers.",
            "PASS" if exact_matches else "WARNING",
            "WARNING" if not exact_matches else "INFO",
            affected_records=sum(len(group) for group in exact_text_groups),
            expected=duplicate_settings["expected_exact_duplicate_groups"],
            observed={"groups": len(exact_text_groups), "records": exact_text_records},
            limitations="Repeated administrative templates can produce legitimate exact or near-identical text.",
            recommendation="Compare duplicate groups against declared duplicate anomalies and review exceptions.",
        ),
        CheckResult(
            "APPROXIMATE_DUPLICATES",
            "Check approximate text similarity using RapidFuzz.",
            "NOT_EXECUTED" if fuzz is None else ("WARNING" if near_pairs else "PASS"),
            "WARNING" if near_pairs or fuzz is None else "INFO",
            affected_records=len(near_pairs),
            expected=f"similarity below {threshold} unless reviewed",
            observed="RapidFuzz unavailable" if fuzz is None else len(near_pairs),
            limitations="Similarity is lexical, not semantic; common administrative wording can create false positives.",
            recommendation="Review high-similarity pairs, especially across different template groups.",
            mandatory=True,
        ),
    ]
    return checks, issues, evidence

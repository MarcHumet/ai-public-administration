"""Category, declared-error, and language-distribution checks."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any

from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id
from .schema import parse_date_value, split_labels

_OCR_MARKER = re.compile(r"(?i)\b(?:IB1|2O2\d|l50,OO|OCR:\s*l50,OO)\b")
_ORTHOGRAPHIC_MARKERS = re.compile(
    r"(?i)\b(?:documentacio|devolucio|solicito|liquidacio|bonificacio|"
    r"domiciliacio|prescripcio)\b"
)
_CA_WORDS = {"amb", "aquest", "demano", "devolució", "sol·licito", "rebut", "dels", "per"}
_ES_WORDS = {"con", "esta", "solicito", "devolución", "recibo", "para", "del", "los"}


def _cramers_v(rows: list[dict[str, str]], left_field: str, right_values: list[Any]) -> float | None:
    left_values = [row.get(left_field, "") for row in rows]
    left_levels = sorted(set(left_values))
    right_levels = sorted(set(right_values))
    if len(left_levels) < 2 or len(right_levels) < 2:
        return None
    table = Counter(zip(left_values, right_values))
    row_totals = Counter(left_values)
    column_totals = Counter(right_values)
    total = len(rows)
    chi_squared = 0.0
    for left in left_levels:
        for right in right_levels:
            observed = table[(left, right)]
            expected = row_totals[left] * column_totals[right] / total
            if expected:
                chi_squared += (observed - expected) ** 2 / expected
    denominator = total * min(len(left_levels) - 1, len(right_levels) - 1)
    return math.sqrt(chi_squared / denominator) if denominator else None


def _declared_errors(row: dict[str, str], separator: str) -> set[str]:
    return set(split_labels(row.get("tipus_error", ""), separator))


def infer_declared_error_evidence(
    dataset: LoadedCsv,
    config: dict[str, Any],
    consistency_evidence: dict[str, set[int]] | None = None,
    duplicate_evidence: dict[str, set[int]] | None = None,
) -> dict[str, set[int]]:
    """Infer only mechanically checkable declared-error evidence."""
    evidence: dict[str, set[int]] = defaultdict(set)
    consistency_evidence = consistency_evidence or {}
    duplicate_evidence = duplicate_evidence or {}
    for error_type, indices in consistency_evidence.items():
        evidence[error_type].update(indices)
    for error_type, indices in duplicate_evidence.items():
        evidence[error_type].update(indices)

    settings = config["administrative_rules"]
    intentional_missing = set(config["csv"]["intentional_missing_fields"])
    category_subjects = settings["category_subjects"]
    date_settings = config["csv"]
    for index, row in enumerate(dataset.rows):
        if any(not row.get(field, "").strip() for field in intentional_missing):
            evidence["VALORS_ABSENTS"].add(index)
        if any("EUR" in row.get(field, "").upper() for field in config["csv"]["fields"]["decimal"]):
            evidence["FORMAT"].add(index)
        text = row.get("text_original", "")
        if _OCR_MARKER.search(text):
            evidence["OCR"].add(index)
        if row.get("categories_secundaries", "").strip():
            evidence["MULTIPLES_INTENCIONS"].add(index)
        expected_subject = category_subjects.get(row.get("categoria_real", ""))
        if expected_subject and row.get("assumpte", "") != expected_subject:
            evidence["ASSUMPTE_ENGANYOS"].add(index)
        for field in (date_settings["fields"]["datetime"], date_settings["fields"]["date"]):
            value = row.get(field, "").strip()
            if not value:
                continue
            fmt = (
                date_settings["canonical_date_formats"]["datetime"]
                if field == date_settings["fields"]["datetime"]
                else date_settings["canonical_date_formats"]["date"]
            )
            _, representation = parse_date_value(
                value, fmt, date_settings.get("accepted_alternative_date_formats", [])
            )
            if representation == "alternate":
                evidence["FORMAT"].add(index)
    return dict(evidence)


def validate_semantics(
    dataset: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue], dict[str, set[int]]]:
    """Validate labels, allowed categories, self-reported error counts, and language."""
    evidence: dict[str, set[int]] = defaultdict(set)
    if not dataset.rows:
        return [
            CheckResult(rule, description, "NOT_EXECUTED", severity, mandatory=mandatory)
            for rule, description, severity, mandatory in (
                ("CATEGORY_DISTRIBUTION", "Check primary and secondary categories.", "ERROR", True),
                ("ERROR_DECLARATIONS", "Check declared intentional-error counts.", "WARNING", True),
                ("LANGUAGE_DISTRIBUTION", "Check declared language distribution.", "WARNING", True),
                ("TEXT_QUALITY", "Check text availability and length.", "WARNING", False),
                ("LINGUISTIC_REVIEW", "Compare declared and heuristic language indicators.", "WARNING", True),
                ("QUALITY_LEVELS", "Check the declared clean/mild/moderate/severe distribution.", "WARNING", True),
            )
        ], [], evidence

    issues: list[ValidationIssue] = []
    checks: list[CheckResult] = []
    expected_categories = config["categories"]["expected_counts"]
    category_values = set(expected_categories)
    observed_categories = Counter(row.get("categoria_real", "").strip() for row in dataset.rows)
    unknown_categories = observed_categories.keys() - category_values
    missing_categories = category_values - observed_categories.keys()
    wrong_category_counts = {
        category: {"expected": expected, "observed": observed_categories.get(category, 0)}
        for category, expected in expected_categories.items()
        if observed_categories.get(category, 0) != expected
    }
    empty_primary = [row for row in dataset.rows if not row.get("categoria_real", "").strip()]
    for row in dataset.rows:
        category = row.get("categoria_real", "").strip()
        if not category or category not in category_values:
            issues.append(ValidationIssue(
                "", "PRIMARY_CATEGORY_INVALID", "UNEXPECTED_ERROR", "ERROR",
                "A primary reference category is empty or outside the configured taxonomy.",
                record_id=safe_record_id(row), field="categoria_real",
            ))

    bad_secondary = 0
    for row in dataset.rows:
        primary = row.get("categoria_real", "").strip()
        secondaries = split_labels(
            row.get("categories_secundaries", ""),
            config["categories"]["secondary_separator"],
        )
        if any(value not in category_values or value == primary for value in secondaries):
            bad_secondary += 1
            issues.append(ValidationIssue(
                "", "SECONDARY_CATEGORY_INVALID", "UNEXPECTED_ERROR", "ERROR",
                "A secondary category is unknown or repeats the primary category.",
                record_id=safe_record_id(row), field="categories_secundaries",
            ))

    checks.append(CheckResult(
        "CATEGORY_DISTRIBUTION",
        "Check primary labels, allowed secondary labels, and per-category counts.",
        "FAIL" if unknown_categories or missing_categories or wrong_category_counts or bad_secondary else "PASS",
        "ERROR" if unknown_categories or missing_categories or wrong_category_counts or bad_secondary else "INFO",
        affected_records=len(empty_primary) + bad_secondary + sum(
            1 for row in dataset.rows if row.get("categoria_real", "").strip() in unknown_categories
        ),
        expected=expected_categories,
        observed=dict(observed_categories),
        recommendation="Review labels against the reference taxonomy; do not infer or rewrite labels with a model.",
        mandatory=True,
    ))

    error_targets = config["distributions"]["intentional_errors"]
    separator = config["categories"]["secondary_separator"]
    declared_counts: Counter[str] = Counter()
    declared_counts_by_row: list[set[str]] = []
    unknown_error_labels = 0
    for index, row in enumerate(dataset.rows):
        declared = _declared_errors(row, separator)
        declared_counts_by_row.append(declared)
        unknown = declared - set(error_targets)
        if unknown:
            unknown_error_labels += 1
            issues.append(ValidationIssue(
                "", "UNKNOWN_ERROR_LABEL", "UNEXPECTED_ERROR", "ERROR",
                "The row contains an unrecognized error-type label.",
                record_id=safe_record_id(row), field="tipus_error",
            ))
        declared_counts.update(declared)
        if "OCR" in declared and _OCR_MARKER.search(row.get("text_original", "")):
            evidence["OCR"].add(index)
        if "ORTOGRAFIC" in declared and _ORTHOGRAPHIC_MARKERS.search(row.get("text_original", "")):
            evidence["ORTOGRAFIC"].add(index)
        if "AMBIGUITAT_SEMANTICA" in declared:
            # Intent is not reliably inferable from a short administrative text.
            continue

    count_mismatches = {
        error: {"expected": target, "observed": declared_counts.get(error, 0)}
        for error, target in error_targets.items()
        if declared_counts.get(error, 0) != target
    }
    checks.append(CheckResult(
        "ERROR_DECLARATIONS",
        "Compare self-reported error-type frequencies with configured targets; this does not verify each alteration.",
        "FAIL" if count_mismatches or unknown_error_labels else "PASS",
        "ERROR" if count_mismatches or unknown_error_labels else "INFO",
        affected_records=unknown_error_labels + len(count_mismatches),
        expected=error_targets,
        observed=dict(declared_counts),
        limitations="Counts describe declarations only; per-row evidence is assessed separately and some text errors require review.",
        recommendation="Investigate count differences and independently verify each declared error where technically possible.",
        mandatory=True,
    ))

    language_targets = config["distributions"]["languages"]
    observed_languages = Counter(row.get("idioma_document", "").strip() for row in dataset.rows)
    language_mismatches = {
        language: {"expected": target, "observed": observed_languages.get(language, 0)}
        for language, target in language_targets.items()
        if observed_languages.get(language, 0) != target
    }
    invalid_languages = set(observed_languages) - set(language_targets)
    per_category_targets = config["distributions"]["languages_per_category"]
    per_category_mismatches = 0
    for category in category_values:
        members = [row for row in dataset.rows if row.get("categoria_real", "") == category]
        for language, expected in per_category_targets.items():
            actual = sum(row.get("idioma_document", "") == language for row in members)
            if actual != expected:
                per_category_mismatches += 1
    checks.append(CheckResult(
        "LANGUAGE_DISTRIBUTION",
        "Check declared CA/ES/MIXT counts overall and per reference category.",
        "FAIL" if language_mismatches or invalid_languages or per_category_mismatches else "PASS",
        "ERROR" if language_mismatches or invalid_languages or per_category_mismatches else "INFO",
        affected_records=sum(language_mismatches.get(key, {}).get("expected", 0) !=
                             language_mismatches.get(key, {}).get("observed", 0)
                             for key in language_mismatches) + per_category_mismatches,
        expected=language_targets,
        observed=dict(observed_languages),
        recommendation="Check language labels and per-category balancing without rewriting source text.",
        mandatory=True,
    ))

    short_text = [
        row for row in dataset.rows
        if len(row.get("text_original", "").strip()) < int(config["duplicates"]["minimum_text_characters"])
    ]
    checks.append(CheckResult(
        "TEXT_QUALITY",
        "Check that document text is present and not unusually short.",
        "WARNING" if short_text else "PASS",
        "WARNING" if short_text else "INFO",
        affected_records=len(short_text),
        expected=f"at least {config['duplicates']['minimum_text_characters']} characters",
        observed=len(short_text),
        limitations="Length is a screening heuristic and does not establish semantic completeness.",
        recommendation="Review short or empty text manually; preserve the original source.",
    ))

    lang_detected_mismatch = 0
    for row in dataset.rows:
        tokens = set(re.findall(r"[a-zà-ÿ]+", row.get("text_original", "").casefold()))
        ca_score = len(tokens & _CA_WORDS)
        es_score = len(tokens & _ES_WORDS)
        detected = "MIXT" if ca_score and es_score else "CA" if ca_score > es_score else "ES" if es_score else "UNKNOWN"
        declared = row.get("idioma_document", "")
        if detected != "UNKNOWN" and declared != detected:
            lang_detected_mismatch += 1
            issues.append(ValidationIssue(
                "", "LANGUAGE_HEURISTIC_DISAGREEMENT", "UNVERIFIED_ERROR", "INFO",
                "A lightweight lexical language heuristic differs from the declared language; human review is required.",
                record_id=safe_record_id(row), field="idioma_document",
            ))
    checks.append(CheckResult(
        "LINGUISTIC_REVIEW",
        "Compare declared language with a small local lexical heuristic.",
        "REVIEW_REQUIRED" if lang_detected_mismatch else "PASS",
        "WARNING" if lang_detected_mismatch else "INFO",
        affected_records=lang_detected_mismatch,
        expected="human review for heuristic disagreements",
        observed={"disagreements": lang_detected_mismatch},
        limitations="This is not a language-identification model; Catalan, Spanish, mixed and very short texts can be misclassified.",
        recommendation="Review disagreements by a competent Catalan/Spanish speaker; never auto-correct labels.",
        mandatory=True,
    ))
    association_values: dict[str, float] = {}
    threshold = float(config["tolerances"]["spurious_association_cramers_v"])
    declared_error_sets = [
        _declared_errors(row, separator)
        for row in dataset.rows
    ]
    for language in language_targets:
        association = _cramers_v(
            dataset.rows,
            "categoria_real",
            [row.get("idioma_document", "") == language for row in dataset.rows],
        )
        if association is not None:
            association_values[f"language:{language}"] = association
    for error_type in error_targets:
        association = _cramers_v(
            dataset.rows,
            "categoria_real",
            [error_type in errors for errors in declared_error_sets],
        )
        if association is not None:
            association_values[f"error:{error_type}"] = association
    high_associations = {
        name: round(value, 4)
        for name, value in association_values.items()
        if value > threshold
    }
    checks.append(CheckResult(
        "SPURIOUS_CORRELATION_SCREEN",
        "Screen category association with declared language and error indicators using Cramer's V.",
        "NOT_EXECUTED" if not association_values else "REVIEW_REQUIRED" if high_associations else "PASS",
        "WARNING" if not association_values or high_associations else "INFO",
        affected_records=len(high_associations),
        expected=f"analyzable indicators and review associations with Cramer's V > {threshold}",
        observed=(
            high_associations
            if high_associations
            else {"maximum_observed": round(max(association_values.values()), 4)}
            if association_values
            else "no category/indicator pair has sufficient variation"
        ),
        limitations="This exploratory association screen is not a causal or fairness assessment; declarations may be inaccurate.",
        recommendation="Review detected associations and confirm them with independent, stratified analysis.",
        mandatory=True,
    ))

    checks.append(CheckResult(
        "QUALITY_LEVELS",
        "Check clean/mild/moderate/severe record totals.",
        "NOT_EXECUTED", "WARNING",
        expected=config["distributions"]["quality_levels"],
        observed="the 40-column CSV has no independent quality-level field",
        limitations="Counting error labels cannot independently establish severity. Generator metadata is not present in this branch.",
        recommendation="Preserve severity metadata in a documented sidecar or add an authorized source of truth before validating these totals.",
        mandatory=True,
    ))
    return checks, issues, dict(evidence)


def verify_error_evidence(
    dataset: LoadedCsv,
    config: dict[str, Any],
    evidence: dict[str, set[int]],
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    """Compare declared error labels with mechanically verifiable evidence."""
    if not dataset.rows:
        return [CheckResult(
            "ERROR_EVIDENCE", "Compare declared error labels with independently detected alterations.",
            "NOT_EXECUTED", "WARNING", mandatory=True,
        )], []

    targets = config["distributions"]["intentional_errors"]
    unverified_types = {"ORTOGRAFIC", "AMBIGUITAT_SEMANTICA"}
    issues: list[ValidationIssue] = []
    mismatches = 0
    review_count = 0
    for index, row in enumerate(dataset.rows):
        declared = _declared_errors(row, config["categories"]["secondary_separator"])
        record_id = safe_record_id(row)
        for error_type in declared:
            if error_type not in targets:
                continue
            if error_type in unverified_types:
                review_count += 1
                issues.append(ValidationIssue(
                    "", f"VERIFY_{error_type}", "UNVERIFIED_ERROR", "WARNING",
                    "This declared text alteration cannot be reliably verified by deterministic rules.",
                    record_id=record_id, field="text_original",
                ))
            elif index in evidence.get(error_type, set()):
                issues.append(ValidationIssue(
                    "", f"VERIFY_{error_type}", "EXPECTED_ERROR", "INFO",
                    "A declared intentional anomaly has matching machine-checkable evidence.",
                    record_id=record_id, field="tipus_error",
                ))
            else:
                mismatches += 1
                issues.append(ValidationIssue(
                    "", f"VERIFY_{error_type}", "UNEXPECTED_ERROR", "WARNING",
                    "A declared anomaly was not corroborated by the configured detector.",
                    record_id=record_id, field="tipus_error",
                ))
        for error_type in targets:
            if error_type in unverified_types or error_type in declared:
                continue
            if index in evidence.get(error_type, set()):
                mismatches += 1
                issues.append(ValidationIssue(
                    "", f"UNDECLARED_{error_type}", "UNEXPECTED_ERROR", "ERROR",
                    "A mechanically detectable anomaly is present but is not declared in tipus_error.",
                    record_id=record_id,
                    field="text_original" if error_type in {"OCR", "DUPLICATS_QUASI_DUPLICATS"} else "",
                ))

    checks = [
        CheckResult(
            "ERROR_EVIDENCE",
            "Verify declared anomalies against independent evidence where deterministic checks are reliable.",
            "FAIL" if mismatches else ("REVIEW_REQUIRED" if review_count else "PASS"),
            "ERROR" if mismatches else ("WARNING" if review_count else "INFO"),
            affected_records=mismatches + review_count,
            expected="declared checkable anomalies corroborated; no undeclared anomalies",
            observed={"mismatches": mismatches, "human_review_items": review_count},
            limitations="Orthographic and semantic intent require language-aware human review; declarations alone are not proof.",
            recommendation="Review mismatches and unresolved text cases against the source specification and ground truth.",
            mandatory=True,
        )
    ]
    return checks, issues

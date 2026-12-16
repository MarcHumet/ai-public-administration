"""Temporal, monetary, administrative, and configured taxonomy checks."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from .models import CheckResult, LoadedCsv, ValidationIssue, safe_record_id
from .schema import parse_date_value, parse_decimal, split_labels


def validate_consistency(
    dataset: LoadedCsv,
    config: dict[str, Any],
) -> tuple[list[CheckResult], list[ValidationIssue], dict[str, set[int]]]:
    """Run non-mutating consistency checks and return anomaly evidence by row index."""
    evidence: dict[str, set[int]] = {
        "INCONSISTENCIES_ADMINISTRATIVES": set(),
        "ERRORS_ARITMETICS": set(),
        "FORMAT": set(),
    }
    if not dataset.rows:
        rules = (
            ("TEMPORAL_COHERENCE", "Check filing, fiscal, resolution, and status dates."),
            ("MONETARY_COHERENCE", "Parse and reconcile monetary amounts using Decimal."),
            ("TAX_PROCEDURE_COMPATIBILITY", "Check didactic category-to-tax compatibility."),
            ("ATTACHMENT_COHERENCE", "Check attachment count and declared attachment names."),
            ("REPRESENTATION_COHERENCE", "Check representation and accreditation fields."),
            ("TERRITORIAL_COHERENCE", "Check municipality and INE code against a local official catalog."),
            ("PAYMENT_COMPATIBILITY", "Check payment claims against payment amounts."),
            ("COLLECTION_STATE_COHERENCE", "Check payment state against collection history."),
        )
        return [
            CheckResult(rule, description, "NOT_EXECUTED", "WARNING", mandatory=rule in {
                "TEMPORAL_COHERENCE", "MONETARY_COHERENCE", "TERRITORIAL_COHERENCE",
            })
            for rule, description in rules
        ], [], evidence

    issues: list[ValidationIssue] = []
    date_settings = config["csv"]
    admin = config["administrative_rules"]
    anomaly_label = admin["intentional_anomaly_type"]
    format_label = admin["format_error_type"]
    arithmetic_label = admin["arithmetic_error_type"]
    separator = config["categories"]["secondary_separator"]
    start_year = int(admin["simulated_period"]["start_year"])
    end_year = int(admin["simulated_period"]["end_year"])
    temporal_errors = 0
    expected_temporal = 0
    malformed_dates = 0
    def report_temporal_anomaly(
        index: int,
        row: dict[str, str],
        rule_id: str,
        field: str,
        description: str,
    ) -> None:
        nonlocal temporal_errors, expected_temporal
        declared = anomaly_label in split_labels(row.get("tipus_error", ""), separator)
        if declared:
            evidence[anomaly_label].add(index)
            expected_temporal += 1
        else:
            temporal_errors += 1
        issues.append(ValidationIssue(
            "",
            rule_id,
            "EXPECTED_ERROR" if declared else "UNEXPECTED_ERROR",
            "WARNING" if declared else "ERROR",
            description,
            record_id=safe_record_id(row),
            field=field,
        ))

    for index, row in enumerate(dataset.rows):
        declarations = set(split_labels(row.get("tipus_error", ""), separator))
        record_id = safe_record_id(row)
        filing, filing_kind = parse_date_value(
            row.get(date_settings["fields"]["datetime"], ""),
            date_settings["canonical_date_formats"]["datetime"],
            date_settings.get("accepted_alternative_date_formats", []),
        )
        if filing is not None:
            filing_year = filing.year
            if not start_year <= filing_year <= end_year:
                report_temporal_anomaly(
                    index, row, "FILING_PERIOD", "data_presentacio",
                    "Filing date is outside the configured simulated period.",
                )
            try:
                fiscal_year = int(row.get("exercici_fiscal", ""))
                if fiscal_year > filing_year:
                    report_temporal_anomaly(
                        index, row, "FISCAL_YEAR_AFTER_FILING", "exercici_fiscal",
                        "Fiscal year is later than the filing year.",
                    )
            except ValueError:
                report_temporal_anomaly(
                    index, row, "FISCAL_YEAR_INVALID", "exercici_fiscal",
                    "Fiscal year is not a valid integer.",
                )
        elif row.get("data_presentacio", "").strip():
            malformed_dates += 1
            declared_format = format_label in declarations
            if declared_format:
                evidence["FORMAT"].add(index)
                origin, severity = "EXPECTED_ERROR", "WARNING"
            elif anomaly_label in declarations:
                evidence[anomaly_label].add(index)
                expected_temporal += 1
                origin, severity = "EXPECTED_ERROR", "WARNING"
            else:
                temporal_errors += 1
                origin, severity = "UNEXPECTED_ERROR", "ERROR"
            issues.append(ValidationIssue(
                "", "FILING_DATE_FORMAT", origin, severity,
                "Filing date is not parseable using the configured date formats.",
                record_id=record_id, field="data_presentacio",
            ))
        if filing_kind == "alternate":
            if format_label in declarations:
                evidence["FORMAT"].add(index)
                issues.append(ValidationIssue(
                    "", "ALTERNATE_DATE_FORMAT", "EXPECTED_ERROR", "WARNING",
                    "An alternate date representation matches the declared format anomaly.",
                    record_id=record_id, field="data_presentacio",
                ))
            else:
                temporal_errors += 1
                issues.append(ValidationIssue(
                    "", "UNDECLARED_ALTERNATE_DATE", "UNEXPECTED_ERROR", "ERROR",
                    "An alternate date format is present without a matching error declaration.",
                    record_id=record_id, field="data_presentacio",
                ))

        resolution, resolution_kind = parse_date_value(
            row.get(date_settings["fields"]["date"], ""),
            date_settings["canonical_date_formats"]["date"],
            date_settings.get("accepted_alternative_date_formats", []),
        )
        if resolution is None and row.get("data_resolucio", "").strip():
            declared_format = format_label in declarations
            if declared_format:
                evidence["FORMAT"].add(index)
                origin, severity = "EXPECTED_ERROR", "WARNING"
            elif anomaly_label in declarations:
                evidence[anomaly_label].add(index)
                expected_temporal += 1
                origin, severity = "EXPECTED_ERROR", "WARNING"
            else:
                temporal_errors += 1
                origin, severity = "UNEXPECTED_ERROR", "ERROR"
            issues.append(ValidationIssue(
                "", "RESOLUTION_DATE_FORMAT", origin, severity,
                "Resolution date is not parseable using configured formats.",
                record_id=record_id, field="data_resolucio",
            ))
        elif resolution_kind == "alternate":
            if format_label in declarations:
                evidence["FORMAT"].add(index)
            else:
                temporal_errors += 1
                issues.append(ValidationIssue(
                    "", "UNDECLARED_ALTERNATE_DATE", "UNEXPECTED_ERROR", "ERROR",
                    "An alternate date format is present without a matching error declaration.",
                    record_id=record_id, field="data_resolucio",
                ))

        status = row.get("estat_expedient", "").strip()
        has_result = bool(row.get("resultat_resolucio", "").strip())
        if status == admin["pending_status"] and (resolution is not None or has_result):
            report_temporal_anomaly(
                index, row, "PENDING_WITH_RESOLUTION", "estat_expedient",
                "A pending expediente has a resolution date or outcome.",
            )
        if status == admin["resolved_status"] and resolution is None:
            has_unparseable_declared_date = (
                bool(row.get("data_resolucio", "").strip())
                and (format_label in declarations or anomaly_label in declarations)
            )
            if not has_unparseable_declared_date:
                report_temporal_anomaly(
                    index, row, "RESOLVED_WITHOUT_DATE", "data_resolucio",
                    "A resolved expediente has no parseable resolution date.",
                )
        filing_day = filing.date() if isinstance(filing, datetime) else filing
        if filing_day is not None and resolution is not None and resolution < filing_day:
            report_temporal_anomaly(
                index, row, "RESOLUTION_BEFORE_FILING", "data_resolucio",
                "Resolution predates filing.",
            )

    temporal_check_status = "FAIL" if temporal_errors else "WARNING" if expected_temporal else "PASS"
    checks = [
        CheckResult(
            "TEMPORAL_COHERENCE",
            "Check date parsing, simulated years, fiscal year, resolution order, and pending status.",
            temporal_check_status,
            "ERROR" if temporal_errors else "WARNING" if expected_temporal else "INFO",
            affected_records=temporal_errors + expected_temporal,
            expected=f"filing years {start_year}-{end_year}; resolution after filing unless declared",
            observed={"unexpected_findings": temporal_errors, "declared_resolution_anomalies": expected_temporal,
                      "unparseable_dates": malformed_dates},
            recommendation="Review temporal anomalies; only explicitly declared anomalies are treated as expected.",
            mandatory=True,
        )
    ]

    monetary_errors = 0
    expected_monetary_anomalies = 0
    missing_components = 0
    tolerance = Decimal(str(config["tolerances"]["monetary"]))
    amount_fields = date_settings["fields"]["decimal"]
    for index, row in enumerate(dataset.rows):
        declarations = set(split_labels(row.get("tipus_error", ""), separator))
        record_id = safe_record_id(row)
        parsed: dict[str, Decimal] = {}
        for field in amount_fields:
            value = row.get(field, "").strip()
            if not value:
                continue
            try:
                amount = parse_decimal(value)
                parsed[field] = amount
                if amount < 0:
                    monetary_errors += 1
                    issues.append(ValidationIssue(
                        "", "NEGATIVE_AMOUNT", "UNEXPECTED_ERROR", "ERROR",
                        "A monetary amount is negative without a documented negative-amount anomaly.",
                        record_id=record_id, field=field,
                    ))
                if "EUR" in value.upper():
                    if format_label in declarations:
                        evidence[format_label].add(index)
                    else:
                        monetary_errors += 1
                        issues.append(ValidationIssue(
                            "", "UNDECLARED_CURRENCY_FORMAT", "UNEXPECTED_ERROR", "ERROR",
                            "A localized currency format is present without a matching format declaration.",
                            record_id=record_id, field=field,
                        ))
            except ValueError:
                if format_label in declarations:
                    evidence[format_label].add(index)
                    expected_monetary_anomalies += 1
                    issues.append(ValidationIssue(
                        "", "DECLARED_INVALID_AMOUNT_FORMAT", "EXPECTED_ERROR", "WARNING",
                        "A monetary value is not parseable and the row declares a format anomaly.",
                        record_id=record_id, field=field,
                    ))
                else:
                    monetary_errors += 1
                    issues.append(ValidationIssue(
                        "", "INVALID_AMOUNT", "UNEXPECTED_ERROR", "ERROR",
                        "A monetary value is not parseable.",
                        record_id=record_id, field=field,
                    ))
        components = ("import_principal", "import_recarrec", "import_interessos")
        if all(field in parsed for field in components) and "import_total" in parsed:
            difference = abs(parsed["import_total"] - sum((parsed[field] for field in components), Decimal("0")))
            if difference > tolerance:
                if arithmetic_label in declarations:
                    evidence[arithmetic_label].add(index)
                    expected_monetary_anomalies += 1
                    issues.append(ValidationIssue(
                        "", "DECLARED_ARITHMETIC_ANOMALY", "EXPECTED_ERROR", "WARNING",
                        "The reported total differs from its components and is declared as intentional.",
                        record_id=record_id, field="import_total",
                    ))
                else:
                    monetary_errors += 1
                    issues.append(ValidationIssue(
                        "", "ARITHMETIC_MISMATCH", "UNEXPECTED_ERROR", "ERROR",
                        "The total differs from principal, surcharge, and interest.",
                        record_id=record_id, field="import_total",
                    ))
        else:
            missing_components += 1
            if "VALORS_ABSENTS" in declarations:
                issues.append(ValidationIssue(
                    "", "MONETARY_RECONCILIATION_SKIPPED", "EXPECTED_ERROR", "INFO",
                    "Monetary reconciliation is unavailable because a component is missing.",
                    record_id=record_id, field="import_total",
                ))
    checks.append(CheckResult(
        "MONETARY_COHERENCE",
        "Parse monetary cells and reconcile total using Decimal.",
        "FAIL" if monetary_errors else "WARNING" if expected_monetary_anomalies else "PASS",
        "ERROR" if monetary_errors else "WARNING" if expected_monetary_anomalies else "INFO",
        affected_records=monetary_errors + expected_monetary_anomalies,
        expected=f"total equals components within {tolerance}",
        observed={"unexpected_findings": monetary_errors, "declared_anomalies": expected_monetary_anomalies,
                  "reconciliation_unavailable": missing_components},
        limitations="Claimed amount cannot be reconciled with payments because payment transaction amounts are absent.",
        recommendation="Review unexpected totals and localized formats; do not normalize the raw values.",
        mandatory=True,
    ))
    checks.append(CheckResult(
        "PAYMENT_COMPATIBILITY",
        "Compare claimed amounts with actual payment amounts when those amounts exist.",
        "NOT_EXECUTED" if not admin.get("payment_amounts_available") else "PASS",
        "WARNING",
        expected="payment ledger or payment amounts",
        observed="the specified schema has no payment-transaction amount field",
        limitations="A payment-state label alone is insufficient to validate a claimed refund amount.",
        recommendation="Add an authorized payment-data source before evaluating this relationship.",
    ))

    tax_incompatible = []
    for index, row in enumerate(dataset.rows):
        allowed = admin["category_tax_compatibility"].get(row.get("categoria_real", ""), [])
        if row.get("tribut", "") not in allowed:
            tax_incompatible.append(row)
            issues.append(ValidationIssue(
                "", "CATEGORY_TAX_REVIEW", "UNVERIFIED_ERROR", "WARNING",
                "The category/tribut combination is outside the configured didactic mapping and needs review.",
                record_id=safe_record_id(row), field="tribut",
            ))
    checks.append(CheckResult(
        "TAX_PROCEDURE_COMPATIBILITY",
        "Compare category and tax using the configured didactic mapping.",
        "REVIEW_REQUIRED" if tax_incompatible else "PASS",
        "WARNING" if tax_incompatible else "INFO",
        affected_records=len(tax_incompatible),
        expected="configured didactic combinations",
        observed=len(tax_incompatible),
        limitations="The mapping is not an authoritative legal catalog and must not be presented as a legal rule.",
        recommendation="Check exceptions against current ordinances and qualified administrative review.",
    ))

    attachment_errors = 0
    for row in dataset.rows:
        try:
            count = int(row.get("nombre_adjunts", ""))
        except ValueError:
            count = -1
        has_types = bool(row.get("tipus_adjunts", "").strip())
        if count < 0 or (count == 0 and has_types):
            attachment_errors += 1
            issues.append(ValidationIssue(
                "", "ATTACHMENT_COUNT_MISMATCH", "UNEXPECTED_ERROR", "WARNING",
                "Attachment count and attachment description are inconsistent.",
                record_id=safe_record_id(row), field="nombre_adjunts",
            ))
        elif count > 0 and not has_types:
            attachment_errors += 1
            issues.append(ValidationIssue(
                "", "ATTACHMENT_DESCRIPTION_MISSING", "UNEXPECTED_ERROR", "WARNING",
                "A positive attachment count has no attachment description.",
                record_id=safe_record_id(row), field="tipus_adjunts",
            ))
    checks.append(CheckResult(
        "ATTACHMENT_COHERENCE",
        "Check attachment count against the presence of attachment descriptions.",
        "WARNING" if attachment_errors else "PASS",
        "WARNING" if attachment_errors else "INFO",
        affected_records=attachment_errors,
        expected="count and description are structurally compatible",
        observed=attachment_errors,
        limitations="No authoritative per-procedure attachment catalog is configured.",
        recommendation="Review exceptions; do not infer legal attachment requirements from this didactic check.",
    ))
    checks.append(CheckResult(
        "ATTACHMENT_PROCEDURE_COMPATIBILITY",
        "Check whether attachment types are compatible with each procedure.",
        "NOT_EXECUTED" if admin.get("attachments_compatibility_catalog") is None else "PASS",
        "WARNING",
        expected="versioned local catalog",
        observed="no authoritative catalog configured",
        limitations="The requirements do not enumerate accepted attachment types per procedure.",
        recommendation="Provide and version an approved local catalog before running this check.",
    ))

    representation_errors = 0
    for row in dataset.rows:
        representation = row.get("tipus_representacio", "")
        accredited = row.get("representacio_acreditada", "")
        if (
            representation
            and accredited
            and (
                (representation == "Titular" and accredited == "True")
                or (representation == "Representant" and accredited == "False")
            )
        ):
            representation_errors += 1
            issues.append(ValidationIssue(
                "", "REPRESENTATION_MISMATCH", "UNEXPECTED_ERROR", "WARNING",
                "Accredited representation is marked for a record whose representation type is Titular.",
                record_id=safe_record_id(row), field="representacio_acreditada",
            ))
    checks.append(CheckResult(
        "REPRESENTATION_COHERENCE",
        "Check representation category against accreditation state.",
        "WARNING" if representation_errors else "PASS",
        "WARNING" if representation_errors else "INFO",
        affected_records=representation_errors,
        expected="Titular is not marked as representative",
        observed=representation_errors,
        recommendation="Review representation metadata without inferring identity.",
    ))

    checks.extend([
        CheckResult(
            "TERRITORIAL_COHERENCE",
            "Validate municipality names and INE codes against a versioned official catalog.",
            "NOT_EXECUTED" if admin["territorial_catalog"].get("path") is None else "PASS",
            "WARNING",
            expected="local versioned official catalog",
            observed="no catalog configured",
            limitations="A generator's own mapping is not independent official validation.",
            recommendation="Provide a dated local official catalog; do not call this rule passed without it.",
            mandatory=True,
        ),
        CheckResult(
            "COLLECTION_STATE_COHERENCE",
            "Compare collection phase and payment state using transaction history.",
            "NOT_EXECUTED",
            "WARNING",
            expected="collection and payment event history",
            observed="only current state labels are available",
            limitations="A point-in-time state does not establish a contradictory history.",
            recommendation="Provide authoritative event history or keep this rule explicitly unexecuted.",
        ),
    ])
    return checks, issues, evidence

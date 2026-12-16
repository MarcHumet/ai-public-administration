"""Reproducible, privacy-safe JSON, Markdown, and CSV reports."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import CheckResult, LoadedCsv, ValidationIssue


ISSUE_FIELDS = [
    "issue_id",
    "rule_id",
    "origin",
    "severity",
    "record_id",
    "field",
    "pii_type",
    "description",
]


def _overall_status(
    checks: list[CheckResult],
    issues: list[ValidationIssue],
    required_checks: list[str],
    strict: bool,
) -> str:
    by_id = {check.rule_id: check for check in checks}
    if any(issue.pii_type and issue.severity == "CRITICAL" for issue in issues):
        return "FAIL"
    blockers = [
        check for check in checks
        if check.status == "FAIL" and check.severity in {"ERROR", "CRITICAL"}
    ]
    if blockers:
        return "FAIL"
    required_pending = [
        rule_id for rule_id in required_checks
        if rule_id not in by_id or by_id[rule_id].status in {"NOT_EXECUTED", "REVIEW_REQUIRED"}
    ]
    mandatory_pending = [
        check for check in checks
        if check.mandatory and check.status in {"NOT_EXECUTED", "REVIEW_REQUIRED"}
    ]
    if required_pending or mandatory_pending:
        return "INCOMPLETE"
    if strict and any(check.status == "WARNING" for check in checks):
        return "FAIL"
    if any(check.status == "WARNING" for check in checks) or any(
        issue.origin == "UNVERIFIED_ERROR" for issue in issues
    ):
        return "PASS_WITH_WARNINGS"
    return "PASS"


def build_report(
    dataset: LoadedCsv,
    checks: list[CheckResult],
    issues: list[ValidationIssue],
    config: dict[str, Any],
    strict: bool = False,
    limitations: list[str] | None = None,
) -> dict[str, Any]:
    """Create the report model from actual check results only."""
    required_checks = config["report"].get("required_checks", [])
    for required_id in required_checks:
        if not any(check.rule_id == required_id for check in checks):
            checks.append(CheckResult(
                required_id,
                f"Required validation check {required_id} was not run.",
                "NOT_EXECUTED",
                "ERROR",
                expected="executed check",
                observed="no check result produced",
                limitations="The check could not be reached with the available input files.",
                recommendation="Provide the required source input and rerun validation.",
                mandatory=True,
            ))

    ordered_issues = sorted(
        issues,
        key=lambda item: (item.rule_id, item.record_id, item.field, item.description),
    )
    sanitized_issues = []
    for index, issue in enumerate(ordered_issues, start=1):
        if not issue.issue_id:
            issue = ValidationIssue(
                issue_id=f"VAL-{index:06d}",
                rule_id=issue.rule_id,
                origin=issue.origin,
                severity=issue.severity,
                description=issue.description,
                record_id=issue.record_id,
                field=issue.field,
                pii_type=issue.pii_type,
            )
        sanitized_issues.append(issue)

    status_counts = {
        "checks_executed": sum(check.status != "NOT_EXECUTED" for check in checks),
        "checks_passed": sum(check.status == "PASS" for check in checks),
        "checks_failed": sum(check.status == "FAIL" for check in checks),
        "checks_not_executed": sum(check.status == "NOT_EXECUTED" for check in checks),
        "expected_errors": sum(issue.origin == "EXPECTED_ERROR" for issue in sanitized_issues),
        "unexpected_errors": sum(issue.origin == "UNEXPECTED_ERROR" for issue in sanitized_issues),
        "privacy_findings": sum(bool(issue.pii_type) for issue in sanitized_issues),
    }
    return {
        "validation_version": config["validation_version"],
        "validation_timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "filename": dataset.path.name,
            "sha256": dataset.sha256 or None,
            "records": len(dataset.rows) if dataset.readable and dataset.fieldnames else None,
            "columns": len(dataset.fieldnames) if dataset.fieldnames else None,
        },
        "overall_status": _overall_status(checks, sanitized_issues, required_checks, strict),
        "summary": status_counts,
        "checks": [check.to_dict() for check in checks],
        "issues": [issue.to_dict() for issue in sanitized_issues],
        "limitations": limitations or [],
    }


def write_reports(report: dict[str, Any], report_dir: Path, config: dict[str, Any]) -> list[Path]:
    """Write all configured reports without including detector match values."""
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / config["report"]["json_filename"]
    markdown_path = report_dir / config["report"]["markdown_filename"]
    issues_path = report_dir / config["report"]["issues_filename"]
    issue_types_path = report_dir / "valydation_issues_types.csv"

    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(_markdown_report(report), encoding="utf-8")
    with issues_path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=ISSUE_FIELDS, lineterminator="\n")
        writer.writeheader()
        for issue in report["issues"]:
            writer.writerow({field: issue.get(field, "") for field in ISSUE_FIELDS})
    
    type_columns = ["field", "origin", "severity", "Tipus_error", "description"]
    unique_types = list(dict.fromkeys(
        tuple(issue.get(col if col != "Tipus_error" else "rule_id", "") for col in type_columns)
        for issue in report["issues"]
    ))
    unique_types.sort(key=lambda row: row[0])
    with issue_types_path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file, lineterminator="\n")
        writer.writerow(type_columns)
        writer.writerows(unique_types)
    
    return [json_path, markdown_path, issues_path, issue_types_path]


def _markdown_report(report: dict[str, Any]) -> str:
    dataset = report["dataset"]
    summary = report["summary"]
    lines = [
        "# Informe de validació de dades",
        "",
        f"- **Estat global:** {report['overall_status']}",
        f"- **Fitxer:** `{dataset['filename']}`",
        f"- **Registres parsejats:** {dataset['records'] if dataset['records'] is not None else 'No disponible'}",
        f"- **Columnes:** {dataset['columns'] if dataset['columns'] is not None else 'No disponible'}",
        f"- **SHA-256:** `{dataset['sha256'] or 'No disponible'}`",
        f"- **Data d'execució (UTC):** {report['validation_timestamp']}",
        "",
        "## Resum",
        "",
        f"- Comprovacions executades: {summary['checks_executed']}",
        f"- Superades: {summary['checks_passed']}",
        f"- Fallides: {summary['checks_failed']}",
        f"- No executades: {summary['checks_not_executed']}",
        f"- Errors intencionats corroborats: {summary['expected_errors']}",
        f"- Incidències inesperades: {summary['unexpected_errors']}",
        f"- Possibles coincidències de privacitat: {summary['privacy_findings']}",
        "",
        "## Comprovacions",
        "",
        "| Regla | Estat | Severitat | Registres afectats |",
        "|---|---|---|---:|",
    ]
    for check in report["checks"]:
        lines.append(
            f"| {check['rule_id']} | {check['status']} | {check['severity']} | "
            f"{check['affected_records']} |"
        )
    lines.extend(["", "## Limitacions", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    if not report["limitations"]:
        lines.append("- La validació tècnica no constitueix una certificació jurídica de compliment.")
    lines.extend([
        "",
        "Les incidències de privacitat es descriuen sense incloure els valors detectats. "
        "Un resultat sense coincidències automàtiques no garanteix l'absència de dades personals.",
        "",
    ])
    return "\n".join(lines)

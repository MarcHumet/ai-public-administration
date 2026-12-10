"""Command-line entry point for privacy-safe synthetic dataset validation."""

from __future__ import annotations

import argparse
import logging
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import yaml

from tax_classifier.validation.consistency import validate_consistency
from tax_classifier.validation.duplicates import validate_duplicates
from tax_classifier.validation.ground_truth import validate_ground_truth
from tax_classifier.validation.leakage import validate_partitions
from tax_classifier.validation.models import CheckResult, LoadedCsv, ValidationIssue
from tax_classifier.validation.privacy import scan_privacy
from tax_classifier.validation.reporting import build_report, write_reports
from tax_classifier.validation.semantic import (
    infer_declared_error_evidence,
    validate_semantics,
    verify_error_evidence,
)
from tax_classifier.validation.structural import (
    load_csv,
    validate_field_values,
    validate_identifiers,
    validate_required_values,
)

LOGGER = logging.getLogger("tax_classifier.validation")
DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "validation.yaml"


class ConfigurationError(ValueError):
    """Raised when validation configuration is missing or internally inconsistent."""


def load_config(path: Path) -> dict[str, Any]:
    """Load and minimally validate the external YAML configuration."""
    path = Path(path)
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ConfigurationError(f"Cannot read configuration file: {path}") from error
    try:
        config = yaml.safe_load(content)
    except yaml.YAMLError as error:
        raise ConfigurationError(f"Invalid YAML configuration: {path}") from error
    if not isinstance(config, dict):
        raise ConfigurationError("Configuration root must be a YAML mapping.")
    required_sections = {
        "validation_version", "paths", "csv", "categories", "distributions",
        "administrative_rules", "privacy", "duplicates", "partitions", "ground_truth", "report",
        "tolerances",
    }
    missing = sorted(required_sections - config.keys())
    if missing:
        raise ConfigurationError(f"Configuration is missing required sections: {', '.join(missing)}")
    columns = config["csv"].get("expected_columns")
    if not isinstance(columns, list) or not columns:
        raise ConfigurationError("csv.expected_columns must be a non-empty list.")
    if len(columns) != len(set(columns)):
        raise ConfigurationError("csv.expected_columns contains duplicate names.")
    if int(config["csv"].get("expected_records", 0)) < 1:
        raise ConfigurationError("csv.expected_records must be positive.")
    expected_records = int(config["csv"]["expected_records"])
    expected_total = sum(int(value) for value in config["categories"]["expected_counts"].values())
    if expected_total != expected_records:
        raise ConfigurationError("Category targets must sum to the expected record count.")
    if sum(int(value) for value in config["distributions"]["languages"].values()) != expected_records:
        raise ConfigurationError("Language targets must sum to the expected record count.")
    language_total = config["distributions"]["languages_per_category"]
    if set(language_total) != set(config["distributions"]["languages"]):
        raise ConfigurationError("Per-category language targets must match the configured languages.")
    if any(
        sum(int(value) for value in language_total.values()) != int(count)
        for count in config["categories"]["expected_counts"].values()
    ):
        raise ConfigurationError("Per-category language targets must sum to each category target.")
    if sum(int(value) for value in config["partitions"]["expected_counts"].values()) != expected_records:
        raise ConfigurationError("Partition size targets must sum to the expected record count.")
    for split_name, expected_count in config["partitions"]["expected_counts"].items():
        if (
            int(config["partitions"]["expected_per_category"][split_name])
            * len(config["categories"]["expected_counts"])
            != int(expected_count)
        ):
            raise ConfigurationError(f"Per-category partition targets do not sum to {split_name} size.")
    if any(int(value) < 0 for value in config["distributions"]["intentional_errors"].values()):
        raise ConfigurationError("Intentional-error targets cannot be negative.")
    if not 0 <= float(config["duplicates"]["similarity_threshold"]) <= 100:
        raise ConfigurationError("duplicates.similarity_threshold must be between 0 and 100.")
    correlation_threshold = float(config["tolerances"]["spurious_association_cramers_v"])
    if not 0 <= correlation_threshold <= 1:
        raise ConfigurationError("spurious_association_cramers_v must be between 0 and 1.")
    try:
        monetary_tolerance = Decimal(str(config["tolerances"]["monetary"]))
        if not monetary_tolerance.is_finite() or monetary_tolerance < 0:
            raise ConfigurationError("Monetary tolerance must be a finite, non-negative decimal.")
    except InvalidOperation as error:
        raise ConfigurationError("Monetary tolerance must be a decimal value.") from error
    if not isinstance(config["report"].get("required_checks"), list):
        raise ConfigurationError("report.required_checks must be a list.")
    return config


def _resolve_path(value: str | Path, base_dir: Path) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (base_dir / path).resolve()


def _read_model_predictors(path: Path) -> list[str] | None:
    """Read an explicit future predictor list without guessing model defaults."""
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        model_config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ConfigurationError(f"Cannot parse model configuration: {path}") from error
    if not isinstance(model_config, dict):
        raise ConfigurationError("Model configuration must be a YAML mapping.")
    predictors = model_config.get("predictors")
    if predictors is None and isinstance(model_config.get("features"), dict):
        predictors = model_config["features"].get("predictors")
    if predictors is None:
        return None
    if not isinstance(predictors, list) or not all(isinstance(item, str) for item in predictors):
        raise ConfigurationError("Model predictors must be a list of field names.")
    return predictors


def _generator_provenance(path: Path) -> CheckResult:
    if not path.is_file() or path.stat().st_size == 0:
        return CheckResult(
            "GENERATOR_PROVENANCE",
            "Check that the dataset generator exposes a fixed seed and version.",
            "NOT_EXECUTED",
            "WARNING",
            expected="versioned generator with fixed seed",
            observed="generator source is empty or unavailable in this branch",
            limitations="A dataset file alone cannot prove its synthetic provenance.",
            recommendation="Review the generator source and generation record on the data-generation branch.",
            mandatory=True,
        )
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return CheckResult(
            "GENERATOR_PROVENANCE",
            "Check that the dataset generator exposes a fixed seed and version.",
            "FAIL",
            "ERROR",
            expected="readable versioned source",
            observed=type(error).__name__,
            recommendation="Restore readable generator source and document its version and seed.",
            mandatory=True,
        )
    has_version = "GENERATOR_VERSION" in source and "version" in source.casefold()
    has_seed = "RANDOM_SEED" in source and "random" in source.casefold()
    return CheckResult(
        "GENERATOR_PROVENANCE",
        "Check that the dataset generator exposes a fixed seed and version.",
        "REVIEW_REQUIRED" if has_version and has_seed else "FAIL",
        "WARNING" if has_version and has_seed else "ERROR",
        expected="generator version and fixed random seed",
        observed={"version_marker": has_version, "seed_marker": has_seed},
        limitations="Static source markers do not prove that the current CSV was generated by this code.",
        recommendation="Retain generation metadata and compare it with the dataset checksum.",
        mandatory=True,
    )


def _prefix_checks(
    checks: list[CheckResult],
    issues: list[ValidationIssue],
    prefix: str,
) -> tuple[list[CheckResult], list[ValidationIssue]]:
    renamed_checks = [
        CheckResult(
            rule_id=f"{prefix}_{check.rule_id}",
            description=check.description,
            status=check.status,
            severity=check.severity,
            affected_records=check.affected_records,
            expected=check.expected,
            observed=check.observed,
            limitations=check.limitations,
            recommendation=check.recommendation,
            mandatory=False,
        )
        for check in checks
    ]
    renamed_issues = [
        ValidationIssue(
            issue_id=issue.issue_id,
            rule_id=f"{prefix}_{issue.rule_id}",
            origin=issue.origin,
            severity=issue.severity,
            description=issue.description,
            record_id=issue.record_id,
            field=issue.field,
            pii_type=issue.pii_type,
        )
        for issue in issues
    ]
    return renamed_checks, renamed_issues


def _empty_source_placeholder(
    path: Path,
    config: dict[str, Any],
) -> tuple[LoadedCsv, list[CheckResult], list[ValidationIssue]]:
    """Load a required source without treating an empty tracked placeholder as data."""
    return load_csv(path, config)


def run_validation(
    config_path: Path,
    dataset_override: Path | None = None,
    ground_truth_override: Path | None = None,
    report_dir_override: Path | None = None,
    privacy_only: bool = False,
    strict: bool = False,
) -> tuple[dict[str, Any], int]:
    """Run configured checks and write privacy-safe reports."""
    config_path = Path(config_path).resolve()
    config = load_config(config_path)
    config_dir = config_path.parent
    dataset_path = (
        Path(dataset_override).resolve()
        if dataset_override is not None
        else _resolve_path(config["paths"]["dataset"], config_dir)
    )
    ground_truth_path = (
        Path(ground_truth_override).resolve()
        if ground_truth_override is not None
        else _resolve_path(config["paths"]["ground_truth"], config_dir)
    )
    report_dir = (
        Path(report_dir_override).resolve()
        if report_dir_override is not None
        else _resolve_path(config["paths"]["reports"], config_dir)
    )

    dataset, checks, issues = _empty_source_placeholder(dataset_path, config)
    ground_truth, gt_read_checks, gt_read_issues = _empty_source_placeholder(ground_truth_path, config)
    prefixed_checks, prefixed_issues = _prefix_checks(gt_read_checks, gt_read_issues, "GT_INPUT")
    checks.extend(prefixed_checks)
    issues.extend(prefixed_issues)

    if privacy_only:
        privacy_checks, privacy_issues = scan_privacy(
            [("raw", dataset), ("ground_truth", ground_truth)],
            config,
        )
        checks.extend(privacy_checks)
        issues.extend(privacy_issues)
    else:
        identifier_checks, identifier_issues = validate_identifiers(dataset, config)
        checks.extend(identifier_checks)
        issues.extend(identifier_issues)
        required_checks, required_issues = validate_required_values(dataset, config)
        checks.extend(required_checks)
        issues.extend(required_issues)
        field_checks, field_issues = validate_field_values(dataset, config)
        checks.extend(field_checks)
        issues.extend(field_issues)

        semantic_checks, semantic_issues, semantic_evidence = validate_semantics(dataset, config)
        checks.extend(semantic_checks)
        issues.extend(semantic_issues)

        consistency_checks, consistency_issues, consistency_evidence = validate_consistency(dataset, config)
        checks.extend(consistency_checks)
        issues.extend(consistency_issues)

        duplicate_checks, duplicate_issues, duplicate_evidence = validate_duplicates(dataset, config)
        checks.extend(duplicate_checks)
        issues.extend(duplicate_issues)

        evidence = infer_declared_error_evidence(
            dataset,
            config,
            consistency_evidence=consistency_evidence,
            duplicate_evidence=duplicate_evidence,
        )
        for error_type, indices in semantic_evidence.items():
            evidence.setdefault(error_type, set()).update(indices)
        error_checks, error_issues = verify_error_evidence(dataset, config, evidence)
        checks.extend(error_checks)
        issues.extend(error_issues)

        gt_checks, gt_issues = validate_ground_truth(dataset, ground_truth, config)
        checks.extend(gt_checks)
        issues.extend(gt_issues)

        privacy_checks, privacy_issues = scan_privacy(
            [("raw", dataset), ("ground_truth", ground_truth)],
            config,
        )
        checks.extend(privacy_checks)
        issues.extend(privacy_issues)

        split_paths = {
            name: _resolve_path(relative_path, config_dir)
            for name, relative_path in config["paths"]["splits"].items()
        }
        model_config_path = _resolve_path(config["paths"]["model_config"], config_dir)
        actual_predictors = _read_model_predictors(model_config_path)
        leakage_checks, leakage_issues = validate_partitions(dataset, split_paths, config)
        checks.extend(leakage_checks)
        issues.extend(leakage_issues)
        # The feature policy is also checked when partitions are unavailable.
        if actual_predictors is not None:
            checks = [
                check for check in checks
                if check.rule_id not in {"FEATURE_ALLOWLIST", "ACTUAL_MODEL_FEATURES"}
            ]
            from tax_classifier.validation.leakage import validate_feature_policy

            checks.extend(validate_feature_policy(config, actual_predictors))

        generator_path = _resolve_path(config["paths"]["generator"], config_dir)
        checks.append(_generator_provenance(generator_path))

    limitations = [
        "Aquesta branca conté CSV buits d'origen, ground truth i particions; no s'han validat 800 expedients.",
        "El generador i els CSV poblats són en una altra branca i no s'han fusionat ni copiat aquí.",
        "No hi ha configurat cap catàleg territorial oficial ni cap catàleg de compatibilitat d'adjunts.",
        "La detecció per patrons no prova l'anonimització ni el compliment del RGPD; cal revisió humana.",
        "La comparació del ground truth i els controls de particions no es poden executar fins que existeixin aquestes dades.",
    ]
    report = build_report(dataset, checks, issues, config, strict=strict, limitations=limitations)
    output_paths = write_reports(report, report_dir, config)
    LOGGER.info("Validation report written to %s.", output_paths[0])

    if report["summary"]["privacy_findings"]:
        return report, 3
    if report["overall_status"] == "FAIL":
        return report, 1
    if report["overall_status"] == "INCOMPLETE":
        return report, 4
    return report, 0


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line parser."""
    parser = argparse.ArgumentParser(description="Validate synthetic tax-document datasets locally.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Validation YAML path.")
    parser.add_argument("--dataset", type=Path, help="Override raw dataset CSV.")
    parser.add_argument("--ground-truth", type=Path, help="Override clean ground-truth CSV.")
    parser.add_argument("--report-dir", type=Path, help="Override report output directory.")
    parser.add_argument("--privacy-only", action="store_true", help="Run local privacy screening only.")
    parser.add_argument("--strict", action="store_true", help="Treat non-blocking warnings as blocking.")
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        help="Override configured logging level.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return the documented process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        logging.basicConfig(
            level=getattr(logging, args.log_level or config["report"].get("logging_level", "INFO")),
            format="%(asctime)s %(levelname)s %(name)s %(message)s",
        )
        report, exit_code = run_validation(
            config_path=args.config,
            dataset_override=args.dataset,
            ground_truth_override=args.ground_truth,
            report_dir_override=args.report_dir,
            privacy_only=args.privacy_only,
            strict=args.strict,
        )
    except ConfigurationError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 2
    except (OSError, yaml.YAMLError) as error:
        LOGGER.exception("Validation execution failed.")
        print(f"Validation execution error: {type(error).__name__}", file=sys.stderr)
        return 2
    except Exception as error:  # Fail explicitly at the CLI boundary; never return a success-shaped report.
        LOGGER.exception("Unexpected validation failure.")
        print(f"Unexpected validation error: {type(error).__name__}", file=sys.stderr)
        return 2

    print(
        f"Validation status: {report['overall_status']} "
        f"(checks passed={report['summary']['checks_passed']}, "
        f"failed={report['summary']['checks_failed']}, "
        f"not executed={report['summary']['checks_not_executed']})"
    )
    report_dir = (
        args.report_dir.resolve()
        if args.report_dir is not None
        else _resolve_path(config["paths"]["reports"], Path(args.config).resolve().parent)
    )
    print(f"Reports: {report_dir}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
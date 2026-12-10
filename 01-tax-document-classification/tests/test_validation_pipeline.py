"""Integration tests for configuration, report generation, and CLI exit codes."""

import json
from pathlib import Path

import yaml

from tax_classifier.validate_dataset import load_config, main, run_validation
from tax_classifier.validation.reporting import build_report
from tax_classifier.validation.semantic import validate_semantics

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_semantic_distribution_and_unknown_label(loaded_csv, config):
    loaded_csv.rows[0]["categoria_real"] = "UNKNOWN"
    checks, issues, _ = validate_semantics(loaded_csv, config)
    category_check = next(check for check in checks if check.rule_id == "CATEGORY_DISTRIBUTION")
    assert category_check.status == "FAIL"
    assert any(issue.rule_id == "PRIMARY_CATEGORY_INVALID" for issue in issues)


def test_unvarying_indicators_do_not_claim_correlation_screen_pass(loaded_csv, config):
    checks, _, _ = validate_semantics(loaded_csv, config)
    correlation = next(check for check in checks if check.rule_id == "SPURIOUS_CORRELATION_SCREEN")
    assert correlation.status == "NOT_EXECUTED"


def test_report_contains_real_counts_and_required_statuses(loaded_csv, config):
    config["report"]["required_checks"] = ["GROUND_TRUTH"]
    report = build_report(loaded_csv, [], [], config, limitations=["Synthetic fixture only."])
    assert report["dataset"]["records"] == 2
    assert report["overall_status"] == "INCOMPLETE"
    assert report["checks"][0]["status"] == "NOT_EXECUTED"


def test_config_validation_rejects_duplicate_columns(tmp_path):
    settings = load_config(PROJECT_ROOT / "configs" / "validation.yaml")
    settings["csv"]["expected_columns"].append(settings["csv"]["expected_columns"][0])
    path = tmp_path / "invalid.yaml"
    path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    try:
        load_config(path)
    except ValueError as error:
        assert "duplicate" in str(error).casefold()
    else:
        raise AssertionError("Duplicate schema columns must be rejected.")


def test_config_validation_rejects_inconsistent_language_targets(tmp_path):
    settings = load_config(PROJECT_ROOT / "configs" / "validation.yaml")
    settings["distributions"]["languages"]["CA"] -= 1
    path = tmp_path / "invalid.yaml"
    path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    try:
        load_config(path)
    except ValueError as error:
        assert "Language targets" in str(error)
    else:
        raise AssertionError("Inconsistent language targets must be rejected.")


def test_pipeline_writes_reports_and_returns_incomplete_for_empty_reference(tmp_path):
    settings = load_config(PROJECT_ROOT / "configs" / "validation.yaml")
    settings["csv"]["expected_records"] = 2
    settings["categories"]["expected_counts"] = {"DEVOLUCIO": 2}
    settings["distributions"]["languages"] = {"CA": 2, "ES": 0, "MIXT": 0}
    settings["distributions"]["languages_per_category"] = {"CA": 2, "ES": 0, "MIXT": 0}
    settings["partitions"]["expected_counts"] = {"train": 2, "validation": 0, "test": 0}
    settings["partitions"]["expected_per_category"] = {"train": 2, "validation": 0, "test": 0}
    settings["distributions"]["intentional_errors"] = {
        error: 0 for error in settings["distributions"]["intentional_errors"]
    }
    settings["duplicates"]["expected_exact_duplicate_groups"] = 0
    settings["paths"]["dataset"] = str(PROJECT_ROOT / "tests" / "fixtures" / "minimal_synthetic.csv")
    settings["paths"]["ground_truth"] = str(tmp_path / "empty_ground_truth.csv")
    settings["paths"]["generator"] = str(tmp_path / "empty_generator.py")
    settings["paths"]["model_config"] = str(tmp_path / "empty_model.yaml")
    settings["paths"]["splits"] = {
        name: str(tmp_path / f"{name}.csv") for name in ("train", "validation", "test")
    }
    settings["paths"]["reports"] = str(tmp_path / "reports")
    (tmp_path / "empty_ground_truth.csv").write_text("", encoding="utf-8")
    (tmp_path / "empty_generator.py").write_text("", encoding="utf-8")
    (tmp_path / "empty_model.yaml").write_text("", encoding="utf-8")
    config_path = tmp_path / "validation.yaml"
    config_path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")

    report, exit_code = run_validation(config_path)
    assert report["overall_status"] == "INCOMPLETE"
    assert report["dataset"]["records"] == 2
    assert exit_code == 4
    assert (tmp_path / "reports" / "data_quality.json").is_file()
    assert (tmp_path / "reports" / "data_quality.md").is_file()
    assert (tmp_path / "reports" / "validation_issues.csv").is_file()
    persisted = json.loads((tmp_path / "reports" / "data_quality.json").read_text(encoding="utf-8"))
    assert persisted["dataset"]["records"] == 2
    assert "no s'han validat 800 expedients" in " ".join(persisted["limitations"])


def test_cli_returns_configuration_error_code(tmp_path):
    invalid_config = tmp_path / "invalid.yaml"
    invalid_config.write_text("not: [valid", encoding="utf-8")
    assert main(["--config", str(invalid_config)]) == 2


def test_privacy_only_mode_returns_privacy_exit_code_for_a_finding(tmp_path):
    settings = load_config(PROJECT_ROOT / "configs" / "validation.yaml")
    settings["paths"]["dataset"] = str(tmp_path / "private_test.csv")
    settings["paths"]["ground_truth"] = str(tmp_path / "empty_ground_truth.csv")
    settings["paths"]["reports"] = str(tmp_path / "reports")
    settings["paths"]["generator"] = str(tmp_path / "empty_generator.py")
    settings["paths"]["model_config"] = str(tmp_path / "empty_model.yaml")
    settings["paths"]["splits"] = {
        name: str(tmp_path / f"{name}.csv") for name in ("train", "validation", "test")
    }
    for name in ("empty_ground_truth.csv", "empty_generator.py", "empty_model.yaml"):
        (tmp_path / name).write_text("", encoding="utf-8")
    source = PROJECT_ROOT / "tests" / "fixtures" / "minimal_synthetic.csv"
    private_csv = tmp_path / "private_test.csv"
    private_csv.write_text(
        source.read_text(encoding="utf-8").replace(
            "He pagat dues vegades el rebut",
            "Contacte reviewer@example.invalid; he pagat dues vegades el rebut",
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "validation.yaml"
    config_path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")
    report, exit_code = run_validation(config_path, privacy_only=True)
    assert exit_code == 3
    assert report["summary"]["privacy_findings"] >= 1
    contents = "\n".join(path.read_text(encoding="utf-8") for path in (tmp_path / "reports").iterdir())
    assert "reviewer@example.invalid" not in contents

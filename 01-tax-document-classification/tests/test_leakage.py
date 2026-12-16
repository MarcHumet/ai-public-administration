"""Tests for partition grouping and feature leakage rules."""

import csv

import tax_classifier.validation.leakage as leakage
from tax_classifier.validation.leakage import validate_feature_policy, validate_partitions
from tax_classifier.validation.models import LoadedCsv


def _write_rows(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def test_feature_policy_rejects_label_as_predictor(config):
    config["partitions"]["allowed_predictors"].append("categoria_real")
    checks = validate_feature_policy(config)
    policy = next(check for check in checks if check.rule_id == "FEATURE_ALLOWLIST")
    assert policy.status == "FAIL"


def test_cross_partition_text_and_template_leakage_are_reported(loaded_csv, config, tmp_path):
    third = dict(loaded_csv.rows[0])
    third["id_expedient"] = "SYN-2025-000003"
    third["id_registre"] = "REG-SYN-000003"
    third["id_rebut"] = "REBUT-SYN-000003"
    third["grup_plantilla"] = "TPL-DEV-003"
    rows = [dict(loaded_csv.rows[0]), dict(loaded_csv.rows[1]), third]
    rows[1]["text_original"] = rows[0]["text_original"]
    rows[0]["grup_plantilla"] = "TPL-SHARED-001"
    rows[1]["grup_plantilla"] = "TPL-SHARED-001"
    source = LoadedCsv(path=loaded_csv.path, fieldnames=loaded_csv.fieldnames, rows=rows)
    config["partitions"]["expected_counts"] = {"train": 1, "validation": 1, "test": 1}
    config["partitions"]["expected_per_category"] = {"train": 1, "validation": 1, "test": 1}
    paths = {name: tmp_path / f"{name}.csv" for name in ("train", "validation", "test")}
    for name, row in zip(paths, rows):
        _write_rows(paths[name], [row], loaded_csv.fieldnames)

    checks, issues = validate_partitions(source, paths, config)
    assert next(check for check in checks if check.rule_id == "PARTITION_LEAKAGE").status == "FAIL"
    assert any(issue.rule_id == "CROSS_PARTITION_EXACT_TEXT" for issue in issues)
    assert next(check for check in checks if check.rule_id == "TEMPLATE_GROUP_LEAKAGE").status == "FAIL"


def test_missing_partitions_are_not_executed(loaded_csv, config, tmp_path):
    paths = {name: tmp_path / f"{name}.csv" for name in ("train", "validation", "test")}
    checks, _ = validate_partitions(loaded_csv, paths, config)
    assert next(check for check in checks if check.rule_id == "PARTITION_LEAKAGE").status == "NOT_EXECUTED"


def test_missing_rapidfuzz_does_not_report_approximate_check_as_pass(
    loaded_csv, config, tmp_path, monkeypatch,
):
    monkeypatch.setattr(leakage, "fuzz", None)
    config["partitions"]["expected_counts"] = {"train": 2, "validation": 2, "test": 2}
    config["partitions"]["expected_per_category"] = {"train": 2, "validation": 2, "test": 2}
    rows = []
    for index in range(6):
        row = dict(loaded_csv.rows[index % 2])
        row["id_expedient"] = f"SYN-2025-{index + 1:06d}"
        row["id_registre"] = f"REG-SYN-{index + 1:06d}"
        row["text_original"] = f"{row['text_original']} cas únic {index}"
        row["grup_plantilla"] = f"TPL-UNIQUE-{index:03d}"
        rows.append(row)
    source = LoadedCsv(path=loaded_csv.path, fieldnames=loaded_csv.fieldnames, rows=rows)
    paths = {name: tmp_path / f"{name}.csv" for name in ("train", "validation", "test")}
    for index, path in enumerate(paths.values()):
        _write_rows(path, rows[index * 2:(index + 1) * 2], loaded_csv.fieldnames)

    checks, _ = validate_partitions(source, paths, config)
    statuses = {check.rule_id: check.status for check in checks}
    assert statuses["APPROXIMATE_TEXT_LEAKAGE"] == "NOT_EXECUTED"
    assert statuses["PARTITION_LEAKAGE"] == "REVIEW_REQUIRED"

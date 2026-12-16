"""Tests for ID-keyed ground-truth comparison."""

from tax_classifier.validation.ground_truth import validate_ground_truth
from tax_classifier.validation.models import LoadedCsv


def test_ground_truth_is_matched_by_id_not_row_order(loaded_csv, config):
    reference = LoadedCsv(
        path=loaded_csv.path,
        fieldnames=list(loaded_csv.fieldnames),
        rows=[dict(row) for row in reversed(loaded_csv.rows)],
    )
    checks, issues = validate_ground_truth(loaded_csv, reference, config)
    assert next(check for check in checks if check.rule_id == "GROUND_TRUTH").status == "PASS"
    assert not issues


def test_category_mismatch_is_reported(loaded_csv, config):
    reference = LoadedCsv(
        path=loaded_csv.path,
        fieldnames=list(loaded_csv.fieldnames),
        rows=[dict(row) for row in loaded_csv.rows],
    )
    reference.rows[0]["categoria_real"] = "RECURS"
    checks, issues = validate_ground_truth(loaded_csv, reference, config)
    assert next(check for check in checks if check.rule_id == "GROUND_TRUTH").status == "FAIL"
    assert any(issue.rule_id == "GROUND_TRUTH_CATEGORY_MISMATCH" for issue in issues)


def test_ground_truth_without_records_is_not_executed(loaded_csv, config):
    empty = LoadedCsv(path=loaded_csv.path, fieldnames=[], rows=[], read_error="empty file")
    checks, _ = validate_ground_truth(loaded_csv, empty, config)
    assert checks[0].status == "NOT_EXECUTED"

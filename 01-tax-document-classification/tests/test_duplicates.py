"""Tests for exact and approximate duplicate screening."""

import tax_classifier.validation.duplicates as duplicates
from tax_classifier.validation.duplicates import normalize_text, validate_duplicates


def test_text_normalization_is_for_comparison_only():
    assert normalize_text("Devolució  d'IBI!") == "devolucio d ibi"


def test_declared_duplicate_pair_is_reported_as_expected(loaded_csv, config):
    loaded_csv.rows[1]["text_original"] = loaded_csv.rows[0]["text_original"]
    for row in loaded_csv.rows:
        row["tipus_error"] = "DUPLICATS_QUASI_DUPLICATS"
    checks, issues, evidence = validate_duplicates(loaded_csv, config)
    assert evidence["DUPLICATS_QUASI_DUPLICATS"] == {0, 1}
    assert all(issue.origin == "EXPECTED_ERROR" for issue in issues)
    assert next(check for check in checks if check.rule_id == "EXACT_TEXT_DUPLICATES").observed == {
        "groups": 1,
        "records": 2,
    }


def test_exact_record_duplicate_is_detected(loaded_csv, config):
    loaded_csv.rows[1] = dict(loaded_csv.rows[0])
    checks, _, _ = validate_duplicates(loaded_csv, config)
    assert next(check for check in checks if check.rule_id == "EXACT_RECORD_DUPLICATES").status == "FAIL"


def test_approximate_pair_uses_configured_threshold(loaded_csv, config):
    config["duplicates"]["similarity_threshold"] = 60.0
    loaded_csv.rows[1]["text_original"] = loaded_csv.rows[0]["text_original"][:-4] + " retornat."
    checks, _, _ = validate_duplicates(loaded_csv, config)
    approximate = next(check for check in checks if check.rule_id == "APPROXIMATE_DUPLICATES")
    assert approximate.observed >= 1


def test_missing_rapidfuzz_is_not_reported_as_pass(loaded_csv, config, monkeypatch):
    monkeypatch.setattr(duplicates, "fuzz", None)
    checks, _, _ = validate_duplicates(loaded_csv, config)
    approximate = next(check for check in checks if check.rule_id == "APPROXIMATE_DUPLICATES")
    assert approximate.status == "NOT_EXECUTED"
    assert approximate.mandatory

"""Tests for temporal and monetary consistency rules."""

from tax_classifier.validation.consistency import validate_consistency


def test_valid_fixture_passes_machine_checkable_coherence(loaded_csv, config):
    checks, issues, evidence = validate_consistency(loaded_csv, config)
    statuses = {check.rule_id: check.status for check in checks}
    assert statuses["TEMPORAL_COHERENCE"] == "PASS"
    assert statuses["MONETARY_COHERENCE"] == "PASS"
    assert not issues
    assert evidence["ERRORS_ARITMETICS"] == set()


def test_declared_pre_filing_resolution_is_expected(loaded_csv, config):
    row = loaded_csv.rows[0]
    row["data_resolucio"] = "2025-02-01"
    row["tipus_error"] = "INCONSISTENCIES_ADMINISTRATIVES"
    checks, issues, evidence = validate_consistency(loaded_csv, config)
    temporal = next(check for check in checks if check.rule_id == "TEMPORAL_COHERENCE")
    assert temporal.status == "WARNING"
    assert 0 in evidence["INCONSISTENCIES_ADMINISTRATIVES"]
    assert any(issue.origin == "EXPECTED_ERROR" for issue in issues)


def test_undeclared_arithmetic_mismatch_fails(loaded_csv, config):
    loaded_csv.rows[0]["import_total"] = "111.00"
    checks, issues, evidence = validate_consistency(loaded_csv, config)
    monetary = next(check for check in checks if check.rule_id == "MONETARY_COHERENCE")
    assert monetary.status == "FAIL"
    assert any(issue.rule_id == "ARITHMETIC_MISMATCH" for issue in issues)
    assert evidence["ERRORS_ARITMETICS"] == set()


def test_declared_localized_amount_is_evidence_for_format_error(loaded_csv, config):
    loaded_csv.rows[0]["import_principal"] = "100,00 EUR"
    loaded_csv.rows[0]["tipus_error"] = "FORMAT"
    _, _, evidence = validate_consistency(loaded_csv, config)
    assert 0 in evidence["FORMAT"]


def test_impossible_date_is_reported(loaded_csv, config):
    loaded_csv.rows[0]["data_presentacio"] = "2025-02-30 10:00:00"
    checks, issues, _ = validate_consistency(loaded_csv, config)
    temporal = next(check for check in checks if check.rule_id == "TEMPORAL_COHERENCE")
    assert temporal.status == "FAIL"
    assert any(issue.rule_id == "FILING_DATE_FORMAT" for issue in issues)


def test_declared_invalid_date_is_expected_and_correlated(loaded_csv, config):
    loaded_csv.rows[0]["data_presentacio"] = "2025-02-30 10:00:00"
    loaded_csv.rows[0]["tipus_error"] = "INCONSISTENCIES_ADMINISTRATIVES"
    checks, issues, evidence = validate_consistency(loaded_csv, config)
    temporal = next(check for check in checks if check.rule_id == "TEMPORAL_COHERENCE")
    assert temporal.status == "WARNING"
    assert 0 in evidence["INCONSISTENCIES_ADMINISTRATIVES"]
    assert any(issue.rule_id == "FILING_DATE_FORMAT" and issue.origin == "EXPECTED_ERROR" for issue in issues)


def test_negative_amount_is_not_treated_as_an_expected_arithmetic_error(loaded_csv, config):
    loaded_csv.rows[0]["import_principal"] = "-100.00"
    checks, issues, _ = validate_consistency(loaded_csv, config)
    monetary = next(check for check in checks if check.rule_id == "MONETARY_COHERENCE")
    assert monetary.status == "FAIL"
    assert any(issue.rule_id == "NEGATIVE_AMOUNT" for issue in issues)

"""Tests for schema parsing and CSV structure."""

import csv

from tax_classifier.validation.schema import parse_date_value, parse_decimal
from tax_classifier.validation.structural import load_csv, validate_field_values


def test_fixture_has_expected_schema(loaded_csv, config):
    dataset, checks, _ = load_csv(loaded_csv.path, config)
    assert len(dataset.rows) == 2
    assert dataset.fieldnames == config["csv"]["expected_columns"]
    assert next(check for check in checks if check.rule_id == "SCHEMA_COLUMNS").status == "PASS"


def test_duplicate_header_is_reported(tmp_path, config):
    path = tmp_path / "duplicate_header.csv"
    path.write_text("id_expedient,id_expedient\nSYN-2025-000001,SYN-2025-000002\n", encoding="utf-8")
    _, checks, _ = load_csv(path, config)
    assert next(check for check in checks if check.rule_id == "DUPLICATE_COLUMNS").status == "FAIL"


def test_malformed_csv_is_not_silently_parsed(tmp_path, config):
    path = tmp_path / "malformed.csv"
    path.write_text('id_expedient,text_original\nSYN-2025-000001,"unterminated\n', encoding="utf-8")
    dataset, checks, issues = load_csv(path, config)
    assert not dataset.readable
    assert checks[0].status == "FAIL"
    assert issues[0].description == "The configured CSV could not be decoded or parsed."


def test_missing_csv_is_not_executed(tmp_path, config):
    dataset, checks, _ = load_csv(tmp_path / "missing.csv", config)
    assert not dataset.readable
    assert checks[0].status == "NOT_EXECUTED"


def test_monetary_and_date_parsers_preserve_error_classification():
    assert parse_decimal("1.250,50 EUR").as_tuple().exponent == -2
    assert parse_decimal("425.80") == parse_decimal("425.8")
    try:
        parse_decimal("1,2,3")
    except ValueError:
        pass
    else:
        raise AssertionError("Malformed monetary text must remain a parse error.")
    parsed, kind = parse_date_value("15/03/26", "%Y-%m-%d", ["%d/%m/%y"])
    assert parsed.isoformat() == "2026-03-15"
    assert kind == "alternate"


def test_duplicate_columns_are_not_lost_by_dict_conversion(tmp_path, config):
    path = tmp_path / "two_headers.csv"
    with path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["id_expedient", "id_expedient"])
        writer.writerow(["SYN-2025-000001", "SYN-2025-000001"])
    dataset, checks, _ = load_csv(path, config)
    assert dataset.fieldnames == ["id_expedient", "id_expedient"]
    assert next(check for check in checks if check.rule_id == "DUPLICATE_COLUMNS").status == "FAIL"


def test_invalid_configured_field_values_are_reported(loaded_csv, config):
    row = loaded_csv.rows[0]
    row["nombre_adjunts"] = "one"
    row["idioma_preferent"] = "English"
    row["import_recarrec"] = ""
    checks, issues = validate_field_values(loaded_csv, config)
    assert checks[0].status == "FAIL"
    assert {issue.field for issue in issues} == {
        "nombre_adjunts", "idioma_preferent", "import_recarrec",
    }


def test_declared_intentional_missing_monetary_value_is_not_unexpected(loaded_csv, config):
    row = loaded_csv.rows[0]
    row["import_recarrec"] = ""
    row["tipus_error"] = "VALORS_ABSENTS"
    checks, issues = validate_field_values(loaded_csv, config)
    assert checks[0].status == "PASS"
    assert issues == []

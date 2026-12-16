"""Tests for local privacy screening and report redaction."""

from tax_classifier.validation.privacy import detect_pii_types, scan_privacy
from tax_classifier.validation.reporting import build_report, write_reports
from tax_classifier.validation.structural import load_csv


def test_reserved_email_and_checksum_valid_test_sentinel_are_detected_without_values():
    number = "0" * 8
    control = "TRWAGMYFPDXBNJZSQVHLCKE"[int(number) % 23]
    candidate = f"DNI: {number}{control}; contact: reviewer@example.invalid"
    assert set(detect_pii_types(candidate)) == {"dni", "email"}


def test_synthetic_markers_and_common_numeric_fields_are_not_pii():
    assert detect_pii_types("SYN-2025-000001") == []
    assert detect_pii_types("REG-SYN-000001") == []
    assert detect_pii_types("CONTR-SYN-0001") == []
    assert detect_pii_types("08279; 1.250,50 EUR; 2025-03-15; article 95") == []
    assert detect_pii_types("Matrícula de vehículo omitida") == []


def test_privacy_report_does_not_repeat_detected_values(loaded_csv, config, tmp_path, caplog):
    caplog.set_level("INFO")
    number = "0" * 8
    control = "TRWAGMYFPDXBNJZSQVHLCKE"[int(number) % 23]
    sensitive_test_value = f"{number}{control}"
    loaded_csv.rows[0]["text_original"] = f"Test DNI {sensitive_test_value} reviewer@example.invalid"
    checks, issues = scan_privacy([("raw", loaded_csv)], config)
    report = build_report(loaded_csv, checks, issues, config)
    write_reports(report, tmp_path, config)
    for path in tmp_path.iterdir():
        content = path.read_text(encoding="utf-8")
        assert sensitive_test_value not in content
        assert "reviewer@example.invalid" not in content
    assert sensitive_test_value not in caplog.text
    assert "reviewer@example.invalid" not in caplog.text
    assert report["summary"]["privacy_findings"] >= 2


def test_privacy_scan_includes_duplicate_header_cells(tmp_path, config):
    path = tmp_path / "duplicate_header.csv"
    path.write_text(
        "id_expedient,text_original,text_original\n"
        "SYN-2025-000001,synthetic text,reviewer@example.invalid\n",
        encoding="utf-8",
    )
    dataset, _, _ = load_csv(path, config)
    _, issues = scan_privacy([("raw", dataset)], config)
    assert any(issue.pii_type == "email" and issue.field == "text_original" for issue in issues)
    assert all("reviewer@example.invalid" not in issue.description for issue in issues)
"""Shared, entirely synthetic fixtures for validation tests."""

from __future__ import annotations

import copy
import csv
from pathlib import Path

import pytest

from tax_classifier.validate_dataset import load_config
from tax_classifier.validation.models import LoadedCsv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = Path(__file__).parent / "fixtures" / "minimal_synthetic.csv"


@pytest.fixture
def config() -> dict:
    """Provide the checked-in config with expectations reduced for two-row fixtures."""
    settings = copy.deepcopy(load_config(PROJECT_ROOT / "configs" / "validation.yaml"))
    settings["csv"]["expected_records"] = 2
    settings["categories"]["expected_counts"] = {"DEVOLUCIO": 2}
    settings["distributions"]["languages"] = {"CA": 2, "ES": 0, "MIXT": 0}
    settings["distributions"]["languages_per_category"] = {"CA": 2, "ES": 0, "MIXT": 0}
    settings["distributions"]["intentional_errors"] = {
        error: 0 for error in settings["distributions"]["intentional_errors"]
    }
    settings["duplicates"]["expected_exact_duplicate_groups"] = 0
    settings["duplicates"]["expected_duplicate_rows"] = 0
    settings["report"]["required_checks"] = []
    return settings


@pytest.fixture
def valid_rows() -> list[dict[str, str]]:
    """Read two artificial records from the committed fixture."""
    with FIXTURE_PATH.open(encoding="utf-8", newline="") as fixture_file:
        return list(csv.DictReader(fixture_file))


@pytest.fixture
def loaded_csv(valid_rows: list[dict[str, str]]) -> LoadedCsv:
    """Wrap fixture rows with the same model returned by the real CSV loader."""
    return LoadedCsv(
        path=FIXTURE_PATH,
        fieldnames=list(valid_rows[0]),
        rows=[dict(row) for row in valid_rows],
        sha256="synthetic-fixture",
    )

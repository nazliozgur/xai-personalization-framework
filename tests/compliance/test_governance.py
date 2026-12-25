"""Threshold checks report a number against a threshold. They must never claim compliance."""
import json

import pytest

from src.compliance.governance import BELOW, MET, NO_EVIDENCE, ThresholdChecks

CHECKS = [("check_data_quality", 80), ("check_fairness", 0.80), ("check_explanation_fidelity", 0.90)]


@pytest.mark.parametrize("name, threshold", CHECKS)
def test_value_is_compared_with_the_threshold(name, threshold):
    check = getattr(ThresholdChecks(), name)
    assert check(threshold)["result"] == MET
    assert check(threshold - 0.01)["result"] == BELOW


@pytest.mark.parametrize("name, _", CHECKS)
@pytest.mark.parametrize("value", [None, float("nan")])
def test_missing_value_is_neither_met_nor_below(name, _, value):
    assert getattr(ThresholdChecks(), name)(value)["result"] == NO_EVIDENCE


def test_report_counts_results_and_makes_no_compliance_claim(tmp_path):
    checks = ThresholdChecks()
    checks.check_data_quality(100)
    checks.check_fairness(0.5)
    checks.check_explanation_fidelity(None)
    path = tmp_path / "report.json"
    report = checks.write_report(path)

    assert report["counts"] == {MET: 1, BELOW: 1, NO_EVIDENCE: 1}
    assert "not a statement of compliance" in report["note"]
    saved = path.read_text(encoding="utf-8")
    assert json.loads(saved) == report
    assert "complian" not in saved.replace(report["note"], "").lower()


def test_report_without_checks_shows_zero_counts(tmp_path):
    report = ThresholdChecks().write_report(tmp_path / "report.json")
    assert report["counts"] == {MET: 0, BELOW: 0, NO_EVIDENCE: 0}

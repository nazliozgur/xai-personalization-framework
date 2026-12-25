"""Compare measured values with thresholds chosen for this project.

A result says only whether a number reached its threshold. The thresholds do not
come from a law or a standard, and meeting them is not evidence of compliance.
"""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

MET = "threshold_met"
BELOW = "below_threshold"
NO_EVIDENCE = "not_enough_evidence"  # nothing was measured

NOTE = (
    "Results of threshold checks. The thresholds were chosen for this project. "
    "This is not a statement of compliance with any law or standard."
)


class ThresholdChecks:
    """Collect threshold results and write them to a file."""

    def __init__(self):
        self.results = {}

    def _check(self, name, value, threshold):
        if value is None or math.isnan(value):
            value, result = None, NO_EVIDENCE
        else:
            result = MET if value >= threshold else BELOW
        self.results[name] = {
            "value": value,
            "threshold": threshold,
            "result": result,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        return self.results[name]

    def check_data_quality(self, score, threshold=80):
        """Data quality score, 0 to 100."""
        return self._check("data_quality", score, threshold)

    def check_fairness(self, ratio, threshold=0.80):
        """Lowest group rate divided by the highest, 0 to 1."""
        return self._check("fairness_ratio", ratio, threshold)

    def check_explanation_fidelity(self, score, threshold=0.90):
        """How closely the explanation follows the model, 0 to 1."""
        return self._check("explanation_fidelity", score, threshold)

    def write_report(self, path="reports/threshold_checks.json"):
        """Write every result and the number of each, without an overall score."""
        found = [r["result"] for r in self.results.values()]
        report = {
            "note": NOTE,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "counts": {k: found.count(k) for k in (MET, BELOW, NO_EVIDENCE)},
            "details": self.results,
        }
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

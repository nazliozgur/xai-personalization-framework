"""Explanation of a decision and the test of that explanation."""
from __future__ import annotations

from typing import Dict, List, Optional

from src.claims.engine import Claim, Decision, Reason, apply_fix, decide

# Limit goes last: a renewed period also changes the waiting period.
FIX_ORDER = ("belge", "mukerrer", "bekleme", "limit")


def follow(c: Claim, reasons: List[Reason]) -> Optional[Decision]:
    """Fix the given reasons and decide again.

    Returns None if any of them cannot be fixed.
    """
    if any(not r.fixable for r in reasons):
        return None
    for code in sorted((r.code for r in reasons), key=FIX_ORDER.index):
        c = apply_fix(c, code)
    return decide(c)


def explain(c: Claim, d: Decision) -> Dict[str, object]:
    """Give all reasons and verify the suggested path by running the engine again."""
    if not d.denied:
        return {"path": "gerekmiyor", "after": None}
    after = follow(c, d.reasons)
    if after is None:
        return {"path": "yok", "after": None}
    return {"path": "doğrulandı" if not after.denied else "yetersiz", "after": after}

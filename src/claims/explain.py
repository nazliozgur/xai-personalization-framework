"""Connects the claims rules to the shared core. Path labels are in Turkish, like the demo."""
from __future__ import annotations

from typing import Dict, List, Optional

from src.claims.engine import Claim, Decision, apply_fix, decide
from src.core import explain as core

# Limit goes last: a renewed period also changes the waiting period.
CLAIMS = core.Module("claims", decide, apply_fix, ("belge", "mukerrer", "bekleme", "limit"))

LABELS = {core.NOT_NEEDED: "gerekmiyor", core.VERIFIED: "doğrulandı", core.INSUFFICIENT: "yetersiz", core.NO_PATH: "yok"}


def follow(c: Claim, reasons: List[core.Reason]) -> Optional[Decision]:
    return core.follow(CLAIMS, c, reasons)


def explain(c: Claim, d: Decision) -> Dict[str, object]:
    e = core.explain(CLAIMS, c, d)
    return {"path": LABELS[e.path], "after": e.after}

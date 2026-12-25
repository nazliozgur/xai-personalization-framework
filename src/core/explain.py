"""Shared core: find every reason, try the fixes, report what held.

The core knows nothing about the subject it works on. A module supplies the decision
and the fixes. A case is blocked when its decision has at least one reason.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

NOT_NEEDED = "not_needed"      # the case is not blocked
VERIFIED = "verified"          # all fixes applied, decision run again, no reason left
INSUFFICIENT = "insufficient"  # all fixes applied, still blocked
NO_PATH = "no_path"            # at least one reason has no fix


@dataclass(frozen=True)
class Reason:
    code: str
    text: str
    fixable: bool
    action: str


@dataclass(frozen=True)
class Module:
    name: str
    decide: Callable[[Any], Any]                # case -> decision with a list called `reasons`
    apply_fix: Callable[[Any, str], Any]        # (case, reason code) -> changed copy, or None if there is no fix
    fix_order: Tuple[str, ...]                  # order in which fixes are applied


@dataclass(frozen=True)
class Explanation:
    decision: Any
    path: str
    after: Optional[Any] = None                 # the decision after all fixes


def follow(module: Module, case: Any, reasons: Iterable[Reason]) -> Optional[Any]:
    """Fix the given reasons and decide again. None if any of them has no fix."""
    reasons = list(reasons)
    if any(not r.fixable for r in reasons):
        return None
    for code in sorted((r.code for r in reasons), key=module.fix_order.index):
        case = module.apply_fix(case, code)
        if case is None:
            return None
    return module.decide(case)


def explain(module: Module, case: Any, decision: Optional[Any] = None) -> Explanation:
    """Give all reasons and test the way out by running the decision again."""
    decision = module.decide(case) if decision is None else decision
    if not decision.reasons:
        return Explanation(decision, NOT_NEEDED)
    after = follow(module, case, decision.reasons)
    if after is None:
        return Explanation(decision, NO_PATH)
    return Explanation(decision, INSUFFICIENT if after.reasons else VERIFIED, after)


def measure(module: Module, cases: List[Any]) -> Dict[str, int]:
    """Count the paths, and how often fixing only the first reason would have failed."""
    out = {"cases": len(cases), "blocked": 0, VERIFIED: 0, INSUFFICIENT: 0, NO_PATH: 0, "first_reason_fails": 0}
    for case in cases:
        e = explain(module, case)
        if e.path == NOT_NEEDED:
            continue
        out["blocked"] += 1
        out[e.path] += 1
        if e.path == VERIFIED:
            out["first_reason_fails"] += bool(follow(module, case, e.decision.reasons[:1]).reasons)
    return out

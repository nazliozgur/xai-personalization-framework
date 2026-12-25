"""The core on its own, with toy modules that have nothing to do with insurance or banking."""
import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from src.core.explain import INSUFFICIENT, NO_PATH, NOT_NEEDED, VERIFIED, Module, Reason, explain, follow, measure


@dataclass
class Result:
    reasons: List[Reason]


def door(fixes=None, unfixable=()):
    """A door with locks. A case is the set of closed locks; a fix opens one lock."""
    fixes = fixes or {k: (lambda case, k=k: case - {k}) for k in "ab"}

    def decide(case):
        return Result([Reason(k, f"lock {k}", k not in unfixable, f"open {k}") for k in sorted(case)])

    return Module("door", decide, lambda case, code: fixes[code](case) if code in fixes else None, tuple("ab"))


def test_open_case_needs_no_path():
    assert explain(door(), frozenset()).path == NOT_NEEDED


def test_all_reasons_are_fixed_and_the_decision_is_run_again():
    e = explain(door(), frozenset("ab"))
    assert [r.code for r in e.decision.reasons] == ["a", "b"]
    assert e.path == VERIFIED and e.after.reasons == []


def test_a_fix_that_does_not_work_is_never_verified():
    """The module claims that 'b' can be fixed, but its fix changes nothing."""
    broken = door({"a": lambda case: case - {"a"}, "b": lambda case: case})
    assert explain(broken, frozenset("ab")).path == INSUFFICIENT


def test_one_unfixable_reason_means_no_path():
    e = explain(door(unfixable="b"), frozenset("ab"))
    assert e.path == NO_PATH and e.after is None


def test_a_reason_marked_fixable_without_a_fix_means_no_path():
    assert explain(door({"a": lambda case: case - {"a"}}), frozenset("ab")).path == NO_PATH


def test_fixes_run_in_the_order_given_by_the_module():
    seen = []
    m = door({k: (lambda case, k=k: seen.append(k) or case - {k}) for k in "ab"})
    follow(m, frozenset("ab"), list(reversed(m.decide(frozenset("ab")).reasons)))
    assert seen == ["a", "b"]


def test_measure_counts_first_reason_failures_only_where_a_path_exists():
    cases = [frozenset(), frozenset("a"), frozenset("ab")]
    assert measure(door(), cases) == {"cases": 3, "blocked": 2, "verified": 2, "insufficient": 0, "no_path": 0,
                                      "first_reason_fails": 1}


def test_core_does_not_import_a_module():
    for f in Path("src/core").glob("*.py"):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not [n for n in names if n.startswith(("src.", "drafts")) and not n.startswith("src.core")], f.name
            assert not (isinstance(node, ast.ImportFrom) and node.level > 1), f.name


def test_core_uses_no_sector_words():
    text = " ".join(p.read_text(encoding="utf-8") for p in Path("src/core").glob("*.py")).lower()
    assert not re.findall(r"insur\w*|claim\w*|bank\w*|policyholder\w*", text)

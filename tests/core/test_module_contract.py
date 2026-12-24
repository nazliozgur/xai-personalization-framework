"""Rules that every module must keep. A new module is added to MODULES and gets the same tests."""
import copy
from itertools import combinations

import pytest

from drafts.profitability import PROFITABILITY, make_customers
from src.claims.explain import CLAIMS
from src.claims.synthetic import make_claims
from src.core.explain import INSUFFICIENT, NO_PATH, NOT_NEEDED, VERIFIED, explain, follow, measure

MODULES = [(CLAIMS, make_claims), (PROFITABILITY, make_customers)]


@pytest.fixture(scope="module", params=MODULES, ids=lambda p: p[0].name)
def sample(request):
    module, make = request.param
    return module, make(3000, 11)


def test_sample_reaches_both_blocked_and_open_cases(sample):
    module, cases = sample
    blocked = sum(bool(module.decide(c).reasons) for c in cases)
    assert 0 < blocked < len(cases)


def test_same_case_gives_same_decision_and_stays_unchanged(sample):
    module, cases = sample
    for c in cases[:500]:
        before = copy.deepcopy(c)
        assert module.decide(c) == module.decide(c)
        explain(module, c)
        assert c == before


def test_each_reason_is_named_once_and_has_text(sample):
    module, cases = sample
    for c in cases:
        reasons = module.decide(c).reasons
        assert len({r.code for r in reasons}) == len(reasons)
        assert all(r.text and r.action for r in reasons)


def test_fixable_means_there_is_a_fix_and_unfixable_means_there_is_none(sample):
    module, cases = sample
    for c in cases:
        for r in module.decide(c).reasons:
            assert (module.apply_fix(c, r.code) is not None) == r.fixable, r.code
            assert (r.code in module.fix_order) == r.fixable, r.code


def test_path_label_matches_a_rerun_done_without_the_core(sample):
    module, cases = sample
    for c in cases:
        d, e = module.decide(c), explain(module, c)
        if not d.reasons:
            assert e.path == NOT_NEEDED
        elif not all(r.fixable for r in d.reasons):
            assert e.path == NO_PATH
        else:
            codes = {r.code for r in d.reasons}
            for code in module.fix_order:
                c = module.apply_fix(c, code) if code in codes else c
            assert e.path == (INSUFFICIENT if module.decide(c).reasons else VERIFIED)


def test_numbers_in_the_readme():
    assert measure(CLAIMS, make_claims(10000, 7)) == {
        "cases": 10000, "blocked": 3444, "verified": 2692, "insufficient": 0, "no_path": 752, "first_reason_fails": 249}
    assert measure(PROFITABILITY, make_customers(10000, 7)) == {
        "cases": 10000, "blocked": 3360, "verified": 2350, "insufficient": 838, "no_path": 172, "first_reason_fails": 658}


@pytest.mark.parametrize("module, make, expected", [(CLAIMS, make_claims, 32), (PROFITABILITY, make_customers, 822)],
                         ids=lambda v: getattr(v, "name", None))
def test_known_limit_smaller_set_of_fixes_is_sometimes_enough(module, make, expected):
    """The core asks for all fixes. This counts the cases where fewer would do; see the limits in the README."""
    count = 0
    for c in make(10000, 7):
        e = explain(module, c)
        if e.path == VERIFIED:
            reasons = e.decision.reasons
            count += any(not follow(module, c, some).reasons
                         for n in range(1, len(reasons)) for some in combinations(reasons, n))
    assert count == expected

from dataclasses import replace
from datetime import date

import numpy as np
import pytest

from src.claims.engine import PLAN, Claim, apply_fix, decide
from src.claims.evaluate import evaluate_amounts, evaluate_explanations
from src.claims.explain import explain, follow
from src.claims.synthetic import make_claims, make_history

BASE = Claim("T1", date(2026, 9, 1), date(2026, 3, 1), False, "Ayakta tedavi", "Uzman muayenesi", 2000, True, 0,
             PLAN["Ayakta tedavi"][4])


def test_clean_claim_is_paid_after_copay():
    d = decide(BASE)
    assert (d.outcome, d.eligible, d.copay, d.payable) == ("Onay önerisi", 2000, 400, 1600)


def test_copay_is_taken_from_eligible_not_requested_amount():
    d = decide(replace(BASE, amount=10000, used=22000))
    assert (d.eligible, d.over_limit, d.copay, d.payable) == (8000, 2000, 1600, 6400)


def test_personal_limit_and_extra_copay():
    assert decide(replace(BASE, personal="limitli", personal_limit=500)).payable == 400
    assert decide(replace(BASE, personal="ek katılım", personal_rate=0.2)).payable == 1200


def test_all_reasons_are_reported():
    c = replace(BASE, documents=(), duplicate=True, used=30000)
    assert [r.code for r in decide(c).reasons] == ["limit", "mukerrer", "belge"]


def test_single_reason_advice_can_fail_but_full_path_works():
    c = replace(BASE, documents=(), duplicate=True)
    d = decide(c)
    assert follow(c, d.reasons[:1]).denied
    assert explain(c, d)["path"] == "doğrulandı"


def test_unfixable_reason_never_promises_a_path():
    c = replace(BASE, excluded=True, documents=())
    assert explain(c, decide(c))["path"] == "yok"
    assert apply_fix(c, "genel_istisna") is None


def test_waiting_only_in_first_year():
    c = replace(BASE, coverage="Fizik tedavi", documents=PLAN["Fizik tedavi"][4], service_date=date(2026, 5, 1))
    assert not decide(c).denied
    assert decide(replace(c, first_year=True)).reasons[0].code == "bekleme"


def test_waiting_as_long_as_policy_needs_renewal():
    """Regresyon: ilk sürüm, poliçe bittikten sonraki bir tarihi yol diye gösteriyordu."""
    c = replace(BASE, coverage="Doğum", documents=PLAN["Doğum"][4], first_year=True)
    assert explain(c, decide(c))["path"] == "doğrulandı"
    assert "yenilenirse" in decide(c).reasons[0].action


@pytest.mark.parametrize("seed", [7, 8, 9])
def test_no_suggested_path_ends_in_denial(seed):
    r = evaluate_explanations(make_claims(3000, seed))
    assert "yetersiz" not in r["full_paths"]
    assert sum(r["full_paths"].values()) == r["denied"]


def test_payment_invariants():
    for c in make_claims(3000, 11):
        d = decide(c)
        assert 0 <= d.payable <= d.eligible <= c.amount
        assert d.payable == 0 if d.denied else abs(d.eligible - d.copay - d.payable) < 0.011


def test_data_is_reproducible():
    assert make_claims(200, 3) == make_claims(200, 3)
    assert make_history(200, 3).equals(make_history(200, 3))


def test_amount_model_factors_reproduce_prediction():
    m, r = evaluate_amounts()
    h = make_history(seed=42).iloc[[9500]]
    e, row = m.export(), h.iloc[0]
    log = e["mean"] + e["procedure"][row.procedure] + e["city"][row.city] + e["hospital"][row.hospital] + e["day"] * row.day / 365
    assert np.isclose(np.log(row.amount) - log, m.residual(h)[0], atol=1e-6)
    assert r["recall"] > 0.8

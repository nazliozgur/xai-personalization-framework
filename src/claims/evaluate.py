"""Measurements for the explanations and the amount model. All data is synthetic."""
from __future__ import annotations

import json
from collections import Counter
from typing import Dict, List

import numpy as np

from src.claims.amount_model import AmountModel
from src.claims.engine import Claim, decide
from src.claims.explain import explain, follow
from src.claims.synthetic import make_claims, make_history


def evaluate_explanations(claims: List[Claim]) -> Dict[str, object]:
    dec = [(c, decide(c)) for c in claims]
    denied = [(c, d) for c, d in dec if d.denied]
    multi = [x for x in denied if len(x[1].reasons) > 1]

    def single(rows):
        """Explanation that names only the first reason; follow it if it can be fixed."""
        advised = [(c, follow(c, d.reasons[:1])) for c, d in rows if d.reasons[0].fixable]
        return len(advised), sum(a.denied for _, a in advised)

    paths = Counter(explain(c, d)["path"] for c, d in denied)
    n_all, bad_all = single(denied)
    n_multi, bad_multi = single(multi)
    return {"claims": len(claims), "outcomes": dict(Counter(d.outcome for _, d in dec)), "denied": len(denied),
            "multi_reason": len(multi), "single_advised": n_all, "single_denied_again": bad_all,
            "single_advised_multi": n_multi, "single_denied_again_multi": bad_multi, "full_paths": dict(paths)}


def evaluate_amounts(seed: int = 42):
    h = make_history(seed=seed)
    cut = int(len(h) * 0.75)
    train, test = h.iloc[:cut], h.iloc[cut:]
    m = AmountModel().fit(train)
    flag, truth = m.unusual(test), test.inflated.to_numpy()
    tp = int((flag & truth).sum())
    return m, {"train": len(train), "test": len(test), "inflated": int(truth.sum()), "flagged": int(flag.sum()),
               "caught": tp, "recall": tp / truth.sum(), "precision": tp / flag.sum(),
               "median_abs_error": float(np.median(np.abs(np.exp(-m.residual(test[~truth])) - 1)))}


if __name__ == "__main__":
    model, amounts = evaluate_amounts()
    seeds = {s: evaluate_explanations(make_claims(seed=s)) for s in (7, 8, 9)}
    print(json.dumps({"explanations": seeds, "amount_model": amounts}, ensure_ascii=False, indent=1))

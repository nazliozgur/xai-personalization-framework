from drafts.profitability import PROFITABILITY, decide, make_customers
from src.core.explain import follow


def test_lines_add_up_and_a_loss_always_has_a_reason():
    for c in make_customers(3000, 11):
        d = decide(c)
        assert abs(sum(d.lines.values()) - d.net) <= 0.51
        assert (d.net < 0) == bool(d.reasons)


def test_no_fix_makes_the_customer_less_profitable():
    for c in make_customers(3000, 11):
        d = decide(c)
        for r in d.reasons:
            if r.fixable:
                assert follow(PROFITABILITY, c, [r]).net >= d.net, r.code

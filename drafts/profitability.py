"""Bank customer profitability, a draft second module for the shared core.

Unit costs, rates and customers are fictional. Not reviewed by a banking expert.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Dict, List, Optional

from src.core.explain import Module, Reason

BRANCH, CALL, DIGITAL, SERVICE = 95, 40, 1.5, 1200  # cost per transaction, yearly service cost
LGD, CAPITAL = 0.45, 0.016                           # loss given default, cost of capital


@dataclass(frozen=True)
class Customer:
    loan: float
    margin: float
    deposit: float
    deposit_margin: float
    fees: float
    waived: float
    branch: int
    call: int
    digital: int
    pd: float  # probability of default


@dataclass
class Result:
    outcome: str
    net: int
    lines: Dict[str, float]
    reasons: List[Reason]


def _round(x: float) -> int:
    return math.floor(x + 0.5)


def profit_lines(c: Customer) -> Dict[str, float]:
    return {"loan": c.loan * c.margin, "deposit": c.deposit * c.deposit_margin, "fees": c.fees - c.waived,
            "channel": -(c.branch * BRANCH + c.call * CALL + c.digital * DIGITAL), "service": -SERVICE,
            "risk": -c.loan * c.pd * LGD, "capital": -c.loan * CAPITAL}


def margin_floor(c: Customer) -> float:
    return c.pd * LGD + CAPITAL + 0.005


def decide(c: Customer) -> Result:
    lines = profit_lines(c)
    net = 0.0
    for value in lines.values():  # not sum(): it rounds differently from Python 3.12 on
        net += value
    net = _round(net)
    income = lines["loan"] + lines["deposit"] + lines["fees"]
    out: List[Reason] = []
    if net < 0:
        if c.pd >= 0.12:
            out.append(Reason("risk", "Beklenen kredi zararı yüksek.", False, "Fiyatla çözülmez, risk birimi değerlendirir."))
        if c.waived > 0:
            out.append(Reason("ucret", "Ücret muafiyeti geliri düşürüyor.", True, "Muafiyet, dönem sonunda yenilenmeyebilir."))
        if c.branch * BRANCH > 0.3 * max(income, 1):
            out.append(Reason("sube", "Şube işlemleri gelire göre pahalı.", True,
                              "Şube işlemlerinin %70’i mobile kayarsa maliyet düşer."))
        if c.loan > 0 and c.margin < margin_floor(c):
            out.append(Reason("marj", "Kredi marjı riski ve sermayeyi karşılamıyor.", True,
                              "Kredi yenilenirken marj alt sınıra çekilebilir."))
        if not out:
            out.append(Reason("hacim", "Gelir, sabit hizmet giderini karşılamıyor.", False,
                              "Tek bir düzeltme yok, ilişki bütün olarak ele alınmalı."))
    return Result("Zarar ediyor" if net < 0 else "Başa baş" if net < 2000 else "Kârlı", net, lines, out)


def apply_fix(c: Customer, code: str) -> Optional[Customer]:
    if code == "ucret":
        return replace(c, waived=0)
    if code == "sube":
        move = _round(c.branch * 0.7)
        return replace(c, branch=c.branch - move, digital=c.digital + move)
    if code == "marj":
        return replace(c, margin=max(c.margin, margin_floor(c)))
    return None


PROFITABILITY = Module("profitability", decide, apply_fix, ("ucret", "sube", "marj"))


def _random(seed: int):
    """Mulberry32, the generator of the first JavaScript draft, kept so that the published numbers stay the same."""
    mask = 0xFFFFFFFF
    s = seed
    while True:
        s = (s + 0x6D2B79F5) & mask
        t = ((s ^ (s >> 15)) * (1 | s)) & mask
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & mask)) & mask) ^ t
        yield (t ^ (t >> 14)) / 4294967296


def make_customers(n: int = 10000, seed: int = 7) -> List[Customer]:
    g = _random(seed)
    r = lambda: next(g)  # noqa: E731
    out = []
    for _ in range(n):  # the order of the draws matters
        fees = _round(400 + r() * 3600)
        loan = _round(20 + r() * 380) * 1000 if r() < 0.65 else 0
        margin, deposit, deposit_margin = 0.01 + r() * 0.06, _round(r() * r() * 400) * 1000, 0.012 + r() * 0.015
        waived = _round(fees * (0.5 + r() * 0.5)) if r() < 0.3 else 0
        branch, call, digital = _round(r() * r() * 60), _round(r() * 14), _round(r() * 400)
        out.append(Customer(loan, margin, deposit, deposit_margin, fees, waived, branch, call, digital,
                            0.004 + r() * r() * r() * 0.16))
    return out

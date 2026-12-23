"""Tamamen kurgusal hasar talepleri üretir. Gerçek kişi veya şirket verisi içermez.

Oranlar varsayımdır; sektör istatistiği değildir.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import List

import numpy as np
import pandas as pd

from src.claims.engine import PLAN, Claim

PROCEDURES = {
    "Ayakta tedavi": {"Uzman muayenesi": 2200, "Kan tahlili paketi": 1800, "Küçük müdahale": 4500, "Kontrol muayenesi": 1500},
    "Yatarak tedavi": {"Apandisit ameliyatı": 95000, "Diz artroskopisi": 120000, "Safra kesesi ameliyatı": 110000, "Gözlem yatışı": 28000},
    "Görüntüleme": {"MR": 6500, "Tomografi": 5200, "Ultrason": 2400},
    "Fizik tedavi": {"Bel tedavisi, 10 seans": 14000, "Diz tedavisi, 10 seans": 13000},
    "Doğum": {"Normal doğum": 60000, "Sezaryen": 78000},
}
CITY = {"Büyükşehir": 1.25, "Orta ölçekli il": 1.0, "Küçük il": 0.85}
HOSPITAL = {"A sınıfı": 1.35, "B sınıfı": 1.0, "C sınıfı": 0.8}
COVERAGE_P = [0.46, 0.14, 0.24, 0.11, 0.05]


def make_history(n: int = 12000, seed: int = 42) -> pd.DataFrame:
    """Tutar modeli için geçmiş kayıtlar. 'inflated' yalnızca değerlendirmede kullanılır."""
    rng = np.random.default_rng(seed)
    covs = list(PLAN)
    rows = []
    for _ in range(n):
        cov = covs[rng.choice(5, p=COVERAGE_P)]
        proc = rng.choice(list(PROCEDURES[cov]))
        city, hosp = rng.choice(list(CITY), p=[.55, .3, .15]), rng.choice(list(HOSPITAL), p=[.3, .5, .2])
        day = int(rng.integers(0, 365))
        inflated = rng.random() < 0.04
        amount = (PROCEDURES[cov][proc] * CITY[city] * HOSPITAL[hosp] * (1 + 0.25 * day / 365)
                  * np.exp(rng.normal(0, 0.16)) * (rng.uniform(1.4, 2.8) if inflated else 1))
        rows.append((date(2026, 1, 1) + timedelta(days=day), cov, proc, city, hosp, day, round(amount, -1), inflated))
    cols = ["date", "coverage", "procedure", "city", "hospital", "day", "amount", "inflated"]
    return pd.DataFrame(rows, columns=cols).sort_values("day", kind="mergesort").reset_index(drop=True)


def make_claims(n: int = 10000, seed: int = 7) -> List[Claim]:
    """Karar motorunu sınamak için talepler."""
    rng = np.random.default_rng(seed)
    hist = make_history(n, seed)
    out = []
    for i, h in hist.iterrows():
        limit, *_, docs = PLAN[h.coverage]
        start = h.date - timedelta(days=int(rng.integers(0, 365)))
        if rng.random() < 0.02:
            start = h.date - timedelta(days=int(rng.integers(366, 420)))
        used = limit * (1.0 if rng.random() < 0.05 else rng.beta(1.3, 3))
        personal = rng.choice(["yok", "kapsam dışı", "limitli", "ek katılım"], p=[.88, .03, .05, .04])
        out.append(Claim(
            id=f"S{i:05d}", service_date=h.date, policy_start=start, first_year=bool(rng.random() < 0.4),
            coverage=h.coverage, procedure=h.procedure, amount=float(h.amount), in_network=bool(rng.random() < 0.72),
            used=round(float(used), 2), documents=tuple(d for d in docs if rng.random() > 0.09),
            excluded=bool(rng.random() < 0.03), duplicate=bool(rng.random() < 0.02), personal=str(personal),
            personal_limit=float(rng.integers(1, 20) * 1000) if personal == "limitli" else 0.0,
            personal_rate=0.2 if personal == "ek katılım" else 0.0))
    return out

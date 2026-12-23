"""Decision engine for a fictional health insurance plan.

The rules follow general insurance logic and do not represent any company's
product, tables or terms. The output is a SUGGESTION; the expert decides.
Texts shown to users are in Turkish, like the demo.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

# coverage: (annual limit, waiting days, in-network copay, out-of-network copay, required documents)
PLAN: Dict[str, Tuple[int, int, float, float, Tuple[str, ...]]] = {
    "Ayakta tedavi": (30000, 0, 0.20, 0.40, ("Fatura", "Reçete veya istem")),
    "Yatarak tedavi": (500000, 90, 0.00, 0.20, ("Fatura", "Epikriz")),
    "Görüntüleme": (40000, 0, 0.20, 0.40, ("Fatura", "Reçete veya istem", "Tetkik sonucu")),
    "Fizik tedavi": (25000, 180, 0.20, 0.40, ("Fatura", "Reçete veya istem", "Seans çizelgesi")),
    "Doğum": (80000, 365, 0.20, 0.40, ("Fatura", "Epikriz")),
}


@dataclass(frozen=True)
class Claim:
    id: str
    service_date: date
    policy_start: date
    first_year: bool
    coverage: str
    procedure: str
    amount: float
    in_network: bool
    used: float
    documents: Tuple[str, ...]
    excluded: bool = False            # procedure is under a general exclusion
    duplicate: bool = False           # the same invoice was processed before
    personal: str = "yok"             # none | excluded | limited | extra copay
    personal_limit: float = 0.0       # what is left of the personal exclusion limit
    personal_rate: float = 0.0        # extra copay rate

    @property
    def policy_end(self) -> date:
        return self.policy_start + timedelta(days=365)


@dataclass(frozen=True)
class Reason:
    code: str
    text: str
    fixable: bool
    action: str


@dataclass
class Decision:
    outcome: str
    reasons: List[Reason]
    eligible: float
    over_limit: float
    copay_rate: float
    copay: float
    payable: float
    steps: List[Tuple[str, float]] = field(default_factory=list)

    @property
    def denied(self) -> bool:
        return bool(self.reasons)


def tr_date(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def missing_documents(c: Claim) -> List[str]:
    return [d for d in PLAN[c.coverage][4] if d not in c.documents]


def find_reasons(c: Claim) -> List[Reason]:
    """Return ALL reasons that block payment; do not stop at the first one."""
    limit, waiting, *_ = PLAN[c.coverage]
    out: List[Reason] = []
    if not c.policy_start <= c.service_date < c.policy_end:
        out.append(Reason("police", "Hizmet tarihinde poliçe yürürlükte değil.", False,
                          "Tarih veya poliçe bilgisi hatalıysa düzeltme istenebilir."))
    if c.excluded:
        out.append(Reason("genel_istisna", "İşlem, planın genel istisnaları arasında.", False,
                          "Belgeyle giderilemez; itiraz varsa uzman değerlendirir."))
    if c.personal == "kapsam dışı":
        out.append(Reason("kisisel_istisna", "Bu rahatsızlık kişisel istisnayla kapsam dışında.", False,
                          "Belgeyle giderilemez; itiraz varsa uzman değerlendirir."))
    # The waiting period applies only in the first policy period.
    wait_end = c.policy_start + timedelta(days=waiting)
    if c.first_year and c.service_date < wait_end:
        # If the waiting period fills the policy period, the block ends only after renewal.
        renew = " poliçe yenilenirse" if wait_end >= c.policy_end else ""
        out.append(Reason("bekleme", f"Bekleme süresi {tr_date(wait_end)} tarihinde doluyor.", True,
                          f"{tr_date(wait_end)} ve sonrasındaki hizmetler için{renew} engel kalkar."))
    if c.used >= limit:
        out.append(Reason("limit", "Teminatın yıllık limiti dolmuş.", True,
                          f"Limit, poliçe yenilenirse {tr_date(c.policy_end)} tarihinde yenilenir."))
    if c.duplicate:
        out.append(Reason("mukerrer", "Aynı fatura daha önce işleme alınmış.", True,
                          "Farklı bir hizmete aitse doğru fatura gönderilmeli."))
    miss = missing_documents(c)
    if miss:
        out.append(Reason("belge", "Eksik belge: " + ", ".join(miss) + ".", True,
                          "Şu belgeler tamamlanmalı: " + ", ".join(miss) + "."))
    return out


def decide(c: Claim, unusual: bool = False) -> Decision:
    limit, _, rate_in, rate_out, _ = PLAN[c.coverage]
    reasons = find_reasons(c)
    remaining = max(limit - c.used, 0.0)
    after_limit = min(c.amount, remaining)
    eligible = min(after_limit, c.personal_limit) if c.personal == "limitli" else after_limit
    rate = min((rate_in if c.in_network else rate_out)
               + (c.personal_rate if c.personal == "ek katılım" else 0.0), 1.0)
    copay = round(eligible * rate, 2)
    payable = 0.0 if reasons else round(eligible - copay, 2)
    if reasons:
        outcome = "Belge bekleniyor" if all(r.code == "belge" for r in reasons) else "Ret önerisi"
    elif unusual:
        outcome = "Uzman incelemesi"
    elif eligible < c.amount:
        outcome = "Kısmi onay önerisi"
    else:
        outcome = "Onay önerisi"
    steps = [("Talep tutarı", c.amount), ("Teminat limiti sonrası", after_limit),
             ("Kişisel istisna limiti sonrası", eligible), ("Katılım payı sonrası", round(eligible - copay, 2)),
             ("Ödeme önerisi", payable)]
    return Decision(outcome, reasons, round(eligible, 2), round(c.amount - eligible, 2), rate, copay, payable, steps)


def apply_fix(c: Claim, code: str) -> Optional[Claim]:
    """Apply the change the explanation asks for. None if the reason cannot be fixed."""
    if code == "belge":
        return replace(c, documents=PLAN[c.coverage][4])
    if code == "mukerrer":
        return replace(c, duplicate=False)
    if code == "bekleme":
        wait_end = c.policy_start + timedelta(days=PLAN[c.coverage][1])
        if wait_end < c.policy_end:
            return replace(c, service_date=max(c.service_date, wait_end))
    if code in ("bekleme", "limit"):  # renewed period: the limit resets and there is no waiting period
        return replace(c, policy_start=c.policy_end, service_date=max(c.service_date, c.policy_end),
                       used=0.0, first_year=False)
    return None

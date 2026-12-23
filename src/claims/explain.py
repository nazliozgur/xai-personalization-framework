"""Kararın açıklaması ve açıklamanın sınanması."""
from __future__ import annotations

from typing import Dict, List, Optional

from src.claims.engine import Claim, Decision, Reason, apply_fix, decide

# Limit en sona: yenilenen dönem, bekleme süresini de değiştirir.
FIX_ORDER = ("belge", "mukerrer", "bekleme", "limit")


def follow(c: Claim, reasons: List[Reason]) -> Optional[Decision]:
    """Verilen nedenleri giderip kararı yeniden hesaplar.

    Nedenlerden biri giderilemiyorsa None döner: dürüst cevap 'yol yok' demektir.
    """
    if any(not r.fixable for r in reasons):
        return None
    for code in sorted((r.code for r in reasons), key=FIX_ORDER.index):
        c = apply_fix(c, code)
    return decide(c)


def explain(c: Claim, d: Decision) -> Dict[str, object]:
    """Tüm nedenleri verir ve önerilen yolu motorda yeniden çalıştırarak doğrular."""
    if not d.denied:
        return {"path": "gerekmiyor", "after": None}
    after = follow(c, d.reasons)
    if after is None:
        return {"path": "yok", "after": None}
    return {"path": "doğrulandı" if not after.denied else "yetersiz", "after": after}

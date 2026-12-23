"""Beklenen tutar modeli: log tutar üzerinde ridge regresyon.

Bilinçli olarak basit seçildi. Her etken tutarı bir katsayıyla çarpar; bu yüzden
açıklama yaklaşık değil, modelin kendisidir.
"""
from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd

GROUPS = ("procedure", "city", "hospital")


class AmountModel:
    def __init__(self, alpha: float = 1.0, quantile: float = 0.95):
        self.alpha, self.quantile = alpha, quantile

    def fit(self, df: pd.DataFrame) -> "AmountModel":
        y = np.log(df.amount.to_numpy(float))
        self.levels = {g: sorted(df[g].unique()) for g in GROUPS}
        x = self._matrix(df)
        self.mean = float(np.median(y))
        reg = self.alpha * np.eye(x.shape[1])
        # Şişirilmiş tutarlar eğitimde etiketsizdir; iki tur uç değer ayıklama yapılır.
        keep = np.ones(len(y), bool)
        for _ in range(3):
            self.coef = np.linalg.solve(x[keep].T @ x[keep] + reg, x[keep].T @ (y[keep] - self.mean))
            res = y - self.mean - x @ self.coef
            mad = np.median(np.abs(res - np.median(res))) * 1.4826
            keep = np.abs(res - np.median(res)) < 3 * mad
        self.threshold = float(np.quantile(res, self.quantile))
        return self

    def _matrix(self, df: pd.DataFrame) -> np.ndarray:
        cols = [(df[g] == lv).to_numpy(float) for g in GROUPS for lv in self.levels[g]]
        return np.column_stack(cols + [df.day.to_numpy(float) / 365])

    def residual(self, df: pd.DataFrame) -> np.ndarray:
        return np.log(df.amount.to_numpy(float)) - self.mean - self._matrix(df) @ self.coef

    def unusual(self, df: pd.DataFrame) -> np.ndarray:
        return self.residual(df) > self.threshold

    def export(self) -> Dict[str, object]:
        names = [(g, lv) for g in GROUPS for lv in self.levels[g]]
        out: Dict[str, object] = {g: {} for g in GROUPS}
        for (g, lv), w in zip(names, self.coef):
            out[g][lv] = round(float(w), 8)
        return {**out, "day": round(float(self.coef[-1]), 8), "mean": round(self.mean, 8),
                "threshold": round(self.threshold, 8)}

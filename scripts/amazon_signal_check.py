"""Where does the satisfaction signal in Amazon Reviews 2023 come from?

Usage: python scripts/amazon_signal_check.py All_Beauty.jsonl
Data: huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023
Split by time: oldest 70% for training, newest 15% for testing, the 15% in between is not used.
"""
import sys

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler


def past_only(df: pd.DataFrame, key: str, prior: float) -> pd.DataFrame:
    """For each row, count and smoothed mean of earlier reviews only."""
    g = df.groupby(key, sort=False)["rating"]
    count = g.cumcount()
    mean = (g.cumsum() - df["rating"] + 20 * prior) / (count + 20)
    return pd.DataFrame({f"{key}_log_count": np.log1p(count), f"{key}_mean": mean})


def main(path: str) -> None:
    df = pd.read_json(path, lines=True, dtype={"user_id": str})
    raw = len(df)
    df = df.drop_duplicates(["user_id", "asin", "timestamp", "text"]).sort_values("timestamp", kind="mergesort").reset_index(drop=True)
    a, b = int(len(df) * 0.70), int(len(df) * 0.85)
    y = (df.rating > 3).astype(int)
    print(f"rows: {raw:,} -> after removing duplicates {len(df):,}")
    print(f"users with a single review: {(df.user_id.value_counts() == 1).mean():.1%}")
    print(f"test rows from unseen users: {1 - df.user_id[b:].isin(df.user_id[:a]).mean():.1%}")
    print(f"mean rating: train {df.rating[:a].mean():.2f}, test {df.rating[b:].mean():.2f}")

    vec = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=5, sublinear_tf=True)
    text = df.title.fillna("") + " " + df.text.fillna("")
    m = LogisticRegression(max_iter=300, C=1.0).fit(vec.fit_transform(text[:a]), y[:a])
    print(f"test AUC, review text only: {roc_auc_score(y[b:], m.predict_proba(vec.transform(text[b:]))[:, 1]):.3f}")

    prior = df.rating[:a].mean()
    x = pd.concat([past_only(df, "user_id", prior), past_only(df, "parent_asin", prior)], axis=1)
    x["verified"] = df.verified_purchase.astype(int)
    sc = StandardScaler().fit(x[:a])
    m = LogisticRegression(max_iter=300).fit(sc.transform(x[:a]), y[:a])
    print(f"test AUC, user and product history (updated with every review): {roc_auc_score(y[b:], m.predict_proba(sc.transform(x[b:]))[:, 1]):.3f}")

    g = df[:a].groupby("parent_asin")["rating"].agg(["sum", "count"])
    frozen = df.parent_asin[b:].map((g["sum"] + 20 * prior) / (g["count"] + 20)).fillna(prior)
    print(f"test AUC, product average frozen at the end of training: {roc_auc_score(y[b:], frozen):.3f}")


if __name__ == "__main__":
    main(sys.argv[1])

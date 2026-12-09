"""CAMEL peer ranking: from raw indicators to a 0-100 score per component and overall.

Method (relative ranking, the usual way to compare peer banks in Bolivia):
1. Take each year's December close (latest month for the current year).
2. Compare only institutions of the same type.
3. Rank every indicator from best to worst by its direction (+1: higher is better, -1: lower is better)
   and rescale the rank to 0-100 (100 = best in the group, 0 = worst).
4. A component (C, A, M, E, L) is the mean of its indicators; CAMEL is the simple mean of the five.
"""
from __future__ import annotations

import pandas as pd

COMPONENTS = {"C": "Capital", "A": "Asset quality", "M": "Management (efficiency)", "E": "Earnings", "L": "Liquidity"}


def indicator_scores(raw: pd.DataFrame) -> pd.DataFrame:
    """raw: year, institution, component, indicator_key, value, direction -> adds rank and score (0-100)."""
    df = raw.dropna(subset=["value"]).copy()
    g = df.groupby(["year", "indicator_key"])
    df["rank"] = g["value"].transform(lambda s: (s * df.loc[s.index, "direction"]).rank(ascending=False, method="min"))
    n = g["value"].transform("count")
    df["score"] = 100 * (n - df["rank"]) / (n - 1).where(n > 1)
    return df


def camel_ranking(raw: pd.DataFrame) -> pd.DataFrame:
    """Return one row per year x institution with C, A, M, E, L, CAMEL score and CAMEL rank."""
    s = indicator_scores(raw)
    comp = s.groupby(["year", "institution", "component"])["score"].mean().unstack("component")
    comp = comp[[c for c in COMPONENTS if c in comp]]
    comp["CAMEL"] = comp.mean(axis=1)
    comp["camel_rank"] = comp.groupby(level="year")["CAMEL"].rank(ascending=False, method="min").astype(int)
    return comp.reset_index().sort_values(["year", "camel_rank"])

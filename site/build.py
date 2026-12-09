"""Build the static dashboard (docs/index.html, served by GitHub Pages) from the sample data.

    python site/build.py

Steps: query the sample with DuckDB -> one compact JSON -> inject it, plus the map boundaries, into
site/template.html. The result is a single self-contained HTML file: no server, no Python, no token.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from observatory.db import connect  # noqa: E402

SITE, OUT = ROOT / "site", ROOT / "docs" / "index.html"
SYS = "SYSTEM"
con = connect()

last = con.sql("SELECT max(period) FROM financials WHERE institution = 'SYSTEM'").fetchall()[0][0]
banks = con.sql(f"""SELECT institution FROM financials WHERE period = '{last}' AND line_item = 'TOTAL ASSETS'
                    AND institution <> 'SYSTEM' ORDER BY value_thousand_bs DESC""").df().institution.tolist()
names = dict(con.sql("SELECT institution, name FROM institutions").fetchall())
periods = sorted(con.sql("SELECT DISTINCT period FROM financials WHERE institution = 'SYSTEM'").df().period)
insts = banks + [SYS]


def clean(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), 6)


def wide(df: pd.DataFrame, value: str = "value") -> dict[str, list]:
    w = df.pivot_table(index="period", columns="institution", values=value, aggfunc="sum").reindex(periods)
    return {e: [clean(v) for v in w[e]] if e in w else [None] * len(periods) for e in insts}


def line(items: list[str]) -> dict[str, list]:
    q = "', '".join(items)
    return wide(con.sql(f"SELECT period, institution, value_thousand_bs AS value FROM financials WHERE line_item IN ('{q}')").df())


status = {"Performing": line(["Performing loans"]), "PastDue": line(["Past-due loans"]),
          "Collection": line(["Loans in legal collection"])}
gross = {e: [None if all(status[k][e][i] is None for k in status) else round(sum(status[k][e][i] or 0 for k in status), 1)
             for i in range(len(periods))] for e in insts}
deposits = line(["Deposits from the public", "Deposits from state-owned companies"])
liab, equity = line(["TOTAL LIABILITIES"]), line(["TOTAL EQUITY"])
leverage = {e: [round(a / b, 4) if a and b else None for a, b in zip(liab[e], equity[e], strict=False)] for e in insts}
ratios = {k: wide(con.sql(f"SELECT period, institution, value FROM ratios WHERE ratio_key = '{k}'").df())
          for k in ["roe", "roa", "car", "npl", "liquidity", "provisions", "admin_cost", "spread", "loan_yield", "cost_of_funds"]}
products = {k: line(v) for k, v in {"Demand": ["Demand deposits"], "Savings": ["Savings deposits"],
                                    "Term deposits": ["Term deposits", "Term deposits (book-entry)"],
                                    "State-owned companies": ["Deposits from state-owned companies"]}.items()}
products = {k: {e: v[e][-1] for e in insts} for k, v in products.items()}

# CAMEL
cm = con.sql("SELECT year, period, institution, indicator_key, score, rank FROM camel WHERE starts_with(indicator_key, '_')").df()
camel = {}
for y, g in cm.groupby("year"):
    camel[str(y)] = {"period": g.period.max(), "rows": {}}
    for e, h in g.groupby("institution"):
        row = {k[1:]: round(float(s), 1) for k, s in zip(h.indicator_key, h.score, strict=False)}
        top = h[h.indicator_key == "_CAMEL"]
        row["rank"] = int(top["rank"].iloc[0]) if len(top) else None
        camel[str(y)]["rows"][e] = row

# Condensed statements: December closes and the latest month
cols = [p for p in ["202212", "202312", "202412", "202512"] if p in periods] + [last]
ef = con.sql(f"""SELECT institution, period, statement, line_item, level, line_order, value_thousand_bs AS v FROM financials
                 WHERE period IN ('{"', '".join(cols)}') AND level <= 2""").df()
order = ef[(ef.institution == SYS) & (ef.period == last)].sort_values("line_order")
statements = {"cols": cols, "statements": {}}
for st, label in [("balance_sheet", "Balance sheet"), ("income_statement", "Income statement")]:
    rows = []
    for r in order[order.statement == st].itertuples():
        x = ef[ef.line_item == r.line_item].pivot_table(index="institution", columns="period", values="v")
        rows.append({"c": r.line_item, "s": int(r.level),
                     "v": {e: [None if e not in x.index or p not in x or pd.isna(x.loc[e, p]) else round(float(x.loc[e, p]), 1)
                               for p in cols] for e in insts}})
    statements["statements"][label] = rows

# Loans by sector and by type (latest quarter)
q_last = con.sql("SELECT max(period) FROM loans_by_sector").fetchall()[0][0]
sec = con.sql(f"SELECT institution, sector, value_thousand_bs v FROM loans_by_sector WHERE period = '{q_last}'").df()
top8 = sec[sec.institution == SYS].sort_values("v", ascending=False).sector
top8 = [s for s in top8 if s != "Other"][:8]
sec["sector"] = sec.sector.where(sec.sector.isin(top8), "Other sectors")
sec = sec.groupby(["institution", "sector"]).v.sum()
sectors = {"period": q_last, "order": top8 + ["Other sectors"],
           "data": {e: {k: round(float(v), 1) for k, v in sec[e].items()} for e in insts if e in sec.index.get_level_values(0)}}
lt = con.sql(f"SELECT institution, credit_type, value_thousand_bs v FROM loans_by_type WHERE period = '{q_last}'").df()
lt = lt.groupby(["institution", "credit_type"]).v.sum()
credit = {"period": q_last, "data": {e: {k: round(float(v), 1) for k, v in lt[e].items()} for e in insts if e in lt.index.get_level_values(0)}}

# Deposit-rate curve (BCB) and corporate lending rate
TERMS = ["Savings account"] + [f"Term deposit {d} days" for d in (30, 60, 90, 180, 360, 720, 1080)] + ["Term deposit +1080 days"]
tp = con.sql("""SELECT period, rate_type, avg(rate_pct) r FROM bcb_rates WHERE side = 'deposit' AND currency = 'BOB'
                GROUP BY ALL""").df()
r_last = max(p for p in tp.period.unique() if p <= last)


def minus(p: str, k: int) -> str:
    t = int(p[:4]) * 12 + int(p[4:]) - 1 - k
    return f"{t // 12}{t % 12 + 1:02d}"


curve = {p: [None if tp[(tp.period == p) & (tp.rate_type == t)].empty else round(float(tp[(tp.period == p) & (tp.rate_type == t)].r.iloc[0]), 3)
             for t in TERMS] for p in [r_last, minus(r_last, 12), minus(r_last, 24)]}
corp = con.sql("""SELECT period, institution, rate_pct FROM bcb_rates WHERE side = 'lending' AND currency = 'BOB'
                  AND rate_type = 'Corporate'""").df()
corp_rate = {e: dict(zip(g.period, g.rate_pct.round(3), strict=False)) for e, g in corp[corp.institution.isin(banks)].groupby("institution")}
corp_rate[SYS] = corp.groupby("period").rate_pct.mean().round(3).to_dict()

# Service points by municipality (latest quarter vs. a year earlier)
b_last = con.sql("SELECT max(period) FROM branches").fetchall()[0][0]
b_prev = minus(b_last, 12)
pm = con.sql(f"""SELECT period, region, municipality_key, any_value(municipality) muni, sum(service_points) v FROM branches
                 WHERE period IN ('{b_last}', '{b_prev}') GROUP BY ALL""").df()
points = {"period": b_last, "previous": b_prev, "data": {}}
for r in pm.itertuples():
    k = f"{r.region}|{r.municipality_key}"
    points["data"].setdefault(k, {"m": r.muni, "a": 0, "b": 0})
    points["data"][k]["a" if r.period == b_last else "b"] += int(r.v)
pe = con.sql(f"""SELECT institution, sum(service_points) v, count(DISTINCT CASE WHEN service_points > 0 THEN municipality_key END) mun
                 FROM branches WHERE period = '{b_last}' GROUP BY 1 ORDER BY 2 DESC""").df()
points["institutions"] = [[r.institution, int(r.v), int(r.mun)] for r in pe.itertuples()]

# NPL by region (latest month)
rg = con.sql("""SELECT institution, region, nonperforming_thousand_bs mo, gross_loans_thousand_bs ca FROM loans_by_region
                 WHERE period = (SELECT max(period) FROM loans_by_region)""").df()
npl_region = {e: {r.region: round(r.mo / r.ca, 5) for r in g.itertuples() if r.ca} for e, g in rg.groupby("institution")}

data = {"periods": periods, "last": last, "institutions": banks, "names": {e: names.get(e, e) for e in banks},
        "gross_loans": gross, "deposits": deposits, "leverage": leverage, "status": status, "ratios": ratios,
        "products": products, "camel": camel, "statements": statements, "sectors": sectors, "credit_types": credit,
        "curve": {"terms": TERMS, "data": curve}, "corporate_rate": corp_rate, "points": points, "npl_region": npl_region}

mini = lambda obj: json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")  # noqa: E731
html = (SITE / "template.html").read_text(encoding="utf-8")
html = html.replace("__DATA__", mini(data))
html = html.replace("__GEO_MUN__", mini(json.loads((SITE / "geo" / "municipalities.json").read_text(encoding="utf-8"))))
html = html.replace("__GEO_DEP__", mini(json.loads((SITE / "geo" / "departments.json").read_text(encoding="utf-8"))))
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(html, encoding="utf-8")
print(f"{OUT.relative_to(ROOT)}  {OUT.stat().st_size / 1e6:.2f} MB  ·  {len(banks)} banks  ·  data to {last}")

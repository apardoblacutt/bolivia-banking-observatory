"""Run every query in sql/ against the sample data and write the results to sql/results/*.md.

    python -m observatory.run_sql            # all queries
    python -m observatory.run_sql 05         # only queries whose file name starts with 05
"""
from __future__ import annotations

import sys

import pandas as pd

from .db import ROOT, connect

SQL_DIR = ROOT / "sql"
OUT_DIR = SQL_DIR / "results"


def to_markdown(df) -> str:
    cols = list(df.columns)

    def fmt(v) -> str:
        if pd.isna(v):
            return ""
        return f"{v:,.2f}" if isinstance(v, float) else str(v)

    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def run(prefix: str = "") -> dict[str, object]:
    con = connect()
    OUT_DIR.mkdir(exist_ok=True)
    results = {}
    for path in sorted(SQL_DIR.glob(f"{prefix}*.sql")):
        sql = path.read_text(encoding="utf-8")
        df = con.sql(sql).df()
        question = sql.splitlines()[0].lstrip("- ").strip()
        (OUT_DIR / f"{path.stem}.md").write_text(
            f"# {question}\n\nQuery: [`{path.name}`](../{path.name})\n\n{to_markdown(df)}\n", encoding="utf-8")
        results[path.stem] = df
        print(f"\n== {path.stem}  ({len(df)} rows)\n{df.head(15).to_string(index=False)}")
    return results


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "")

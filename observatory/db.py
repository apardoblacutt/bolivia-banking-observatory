"""DuckDB connection with every sample table registered as a view (financials, ratios, camel, ...)."""
from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample"


def connect(data_dir: Path | str = SAMPLE) -> duckdb.DuckDBPyConnection:
    """Open an in-memory DuckDB database with one view per Parquet/CSV file in ``data_dir``."""
    data_dir = Path(data_dir)
    con = duckdb.connect()
    for path in sorted(data_dir.glob("*.parquet")):
        con.execute(f"CREATE VIEW {path.stem} AS SELECT * FROM read_parquet('{path.as_posix()}')")
    for path in sorted(data_dir.glob("*.csv")):
        con.execute(f"CREATE VIEW {path.stem} AS SELECT * FROM read_csv_auto('{path.as_posix()}')")
    return con

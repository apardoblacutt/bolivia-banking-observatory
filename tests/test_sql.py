from pathlib import Path

import pandas as pd
import pytest

from observatory.camel import camel_ranking
from observatory.db import connect

SQL = Path(__file__).parents[1] / "sql"


@pytest.fixture(scope="module")
def con():
    return connect()


@pytest.mark.parametrize("path", sorted(SQL.glob("*.sql")), ids=lambda p: p.stem)
def test_every_query_runs(con, path):
    df = con.sql(path.read_text()).df()
    assert len(df) > 0


def test_headline_usd_insight(con):
    df = con.sql((SQL / "05_usd_view.sql").read_text()).df().set_index("period")
    last = df.iloc[-1]
    assert last.growth_bs_pct > 40 and last.growth_usd_pct < -15


def test_sql_camel_matches_python_and_published(con):
    sql = con.sql((SQL / "12_camel_score.sql").read_text()).df().set_index("institution")
    raw = con.sql("SELECT * FROM camel WHERE NOT starts_with(indicator_key, '_')").df()
    py = camel_ranking(raw)
    py = py[py.year == py.year.max()].set_index("institution")
    pd.testing.assert_series_equal(sql.camel_score, py.CAMEL.round(1), check_names=False)
    published = con.sql("SELECT institution, score FROM camel WHERE indicator_key = '_CAMEL' AND year = "
                        "(SELECT max(year) FROM camel)").df().set_index("institution").score
    assert (sql.camel_score - published.reindex(sql.index)).abs().max() < 0.06

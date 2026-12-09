from pathlib import Path

import pandas as pd
import pytest

from observatory.asfi_parser import BulletinError, check, parse_bulletin, parse_metadata

FIXTURE = Path(__file__).parent / "fixtures" / "202610_BMU_EstadosFinancieros.zip"


@pytest.fixture(scope="module")
def df():
    return parse_bulletin(FIXTURE)


def test_metadata(df):
    m = df.attrs["metadata"]
    assert (m.period, m.unit, m.institution_type) == ("202610", "thousand_bs", "BANCOS MULTIPLES")


def test_shape(df):
    assert df.institution.nunique() == 13  # 12 banks + system total
    assert "SYSTEM" in set(df.institution)
    assert df.line_item.nunique() > 250


def test_hierarchy(df):
    row = df[(df.institution == "BNB") & (df.line_item == "CARTERA VIGENTE TOTAL")].iloc[0]
    assert row.parent == "CARTERA"


def test_accounting_checks_pass(df):
    assert check(df) == []


def test_check_detects_broken_balance(df):
    bad = df.copy()
    bad.loc[(bad.institution == "BUN") & (bad.line_item == "ACTIVO"), "value_thousand_bs"] += 1_000
    assert any("BUN" in p for p in check(bad))


def test_matches_published_sample(df):
    """The parser output equals the value stored in the sample dataset (built by the production pipeline)."""
    sample = pd.read_parquet(Path(__file__).parents[1] / "data" / "sample" / "financials.parquet")
    ref = sample.query("period == '202610' and institution == 'BUN' and line_item == 'TOTAL ASSETS'").value_thousand_bs.iloc[0]
    got = df.query("institution == 'BUN' and line_item == 'ACTIVO'").value_thousand_bs.iloc[0]
    assert got == pytest.approx(ref, rel=1e-9)


def test_rejects_other_files():
    with pytest.raises(BulletinError):
        parse_metadata([["random"], ["sheet"]])

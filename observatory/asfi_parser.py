"""Simplified parser for ONE type of ASFI bulletin: "Estados financieros por entidad" (balance sheet and
income statement by bank), as published monthly at https://www.asfi.gob.bo.

The production parser (private) handles 30 report types and every layout change since 2005. This one
shows the core ideas on a single, current layout:

1. read the workbook inside the monthly ZIP,
2. read the metadata from the title block (institution type, cut-off date, unit),
3. find the header row of institution codes,
4. rebuild the account hierarchy from the leading spaces of each line item,
5. melt the wide sheet into a tidy long table,
6. run accounting checks before anything is loaded.

Usage:
    python -m observatory.asfi_parser tests/fixtures/202610_BMU_EstadosFinancieros.zip --out financials_202610.csv
    python -m observatory.asfi_parser --download 2026-10 --out financials_202610.csv
"""
from __future__ import annotations

import argparse
import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import pandas as pd

URL = ("https://www.asfi.gob.bo/sites/default/files/estadisticaif/bancos_multiples/"
       "{y}/{m:02d}/{y}{m:02d}_BMU_EstadosFinancieros.zip")
MONTHS = {"ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4, "MAYO": 5, "JUNIO": 6, "JULIO": 7, "AGOSTO": 8,
          "SEPTIEMBRE": 9, "SETIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12}
UNITS = {"EN MILES DE BOLIVIANOS": ("thousand_bs", 1.0), "EN BOLIVIANOS": ("thousand_bs", 0.001)}
CODE = re.compile(r"^[A-Z]{3}$")


class BulletinError(ValueError):
    """The file does not look like the expected bulletin layout."""


@dataclass
class Metadata:
    institution_type: str
    report: str
    period: str  # YYYYMM
    unit: str
    scale: float


def plain(text: str) -> str:
    """Upper case, no accents, single spaces: the key used to compare labels."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip().upper()


def read_workbook(source: str | Path | bytes) -> list[list]:
    """Return the first sheet of the .xlsx inside the ZIP (or of a bare .xlsx) as a list of rows."""
    raw = Path(source).read_bytes() if not isinstance(source, bytes) else source
    if raw[:2] == b"PK" and zipfile.is_zipfile(io.BytesIO(raw)):
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
            if names:
                raw = zf.read(names[0])
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        raise BulletinError(f"not a readable workbook: {exc}") from exc
    return [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]


def parse_metadata(rows: list[list]) -> Metadata:
    """Read the title block: type, report name, 'AL 31 DE OCTUBRE DE 2026' and '(en miles de bolivianos)'."""
    titles = [plain(r[0]) for r in rows[:6] if r and r[0]]
    date = next((t for t in titles if t.startswith("AL ")), None)
    m = re.search(r"DE ([A-Z]+) DE (\d{4})", date or "")
    if not m or m.group(1) not in MONTHS:
        raise BulletinError(f"cut-off date not found in title block: {titles}")
    unit_txt = next((t.strip("() ") for t in titles if t.startswith("(")), "")
    if unit_txt not in UNITS:
        raise BulletinError(f"unknown unit: {unit_txt!r}")
    unit, scale = UNITS[unit_txt]
    return Metadata(institution_type=titles[0], report=titles[1], period=f"{m.group(2)}{MONTHS[m.group(1)]:02d}",
                    unit=unit, scale=scale)


def find_header(rows: list[list]) -> tuple[int, dict[int, str]]:
    """Locate the row of institution codes. Returns (row index, {column: institution code})."""
    for i, row in enumerate(rows[:30]):
        cells = {j: plain(v) for j, v in enumerate(row) if j > 0 and v}
        codes = {j: v for j, v in cells.items() if CODE.match(v)}
        if len(codes) >= 3:
            for j, v in cells.items():
                if v in ("TOTAL SISTEMA", "SISTEMA", "TOTAL"):
                    codes[j] = "SYSTEM"
            return i, codes
    raise BulletinError("header row with institution codes not found")


def parse_bulletin(source: str | Path | bytes) -> pd.DataFrame:
    """Parse the bulletin into a tidy table: one row per period x institution x line item."""
    rows = read_workbook(source)
    meta = parse_metadata(rows)
    header, cols = find_header(rows)
    out, stack = [], []  # stack of (indent, line item) to rebuild parents
    for order, row in enumerate(rows[header + 1:], start=1):
        label = row[0]
        if not isinstance(label, str) or not label.strip():
            continue
        indent = len(label) - len(label.lstrip(" "))
        item = re.sub(r"\s+", " ", label).strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1] if stack else None
        stack.append((indent, item))
        for j, inst in cols.items():
            value = row[j] if j < len(row) else None
            if isinstance(value, (int, float)):
                out.append((meta.period, meta.institution_type, inst, item, parent, indent, order, value * meta.scale))
    df = pd.DataFrame(out, columns=["period", "institution_type", "institution", "line_item", "parent",
                                    "indent", "line_order", "value_thousand_bs"])
    if df.empty:
        raise BulletinError("no numeric values found")
    df.attrs["metadata"] = meta
    return df


def check(df: pd.DataFrame, tol: float = 1.0) -> list[str]:
    """Accounting checks. Returns a list of problems (empty = all good). ``tol`` in thousand Bs."""
    problems = []
    key = df.assign(k=df.line_item.map(plain)).drop_duplicates(["institution", "k"])
    wide = key.pivot(index="institution", columns="k", values="value_thousand_bs")
    for need in ("ACTIVO", "PASIVO", "PATRIMONIO"):
        if need not in wide:
            problems.append(f"missing line item {need}")
    if problems:
        return problems
    gap = (wide["ACTIVO"] - wide["PASIVO"] - wide["PATRIMONIO"]).abs()
    problems += [f"{i}: assets != liabilities + equity (gap {g:,.1f})" for i, g in gap.items() if g > tol]
    if "SYSTEM" in wide.index:
        banks = wide.drop(index="SYSTEM")["ACTIVO"].sum()
        if abs(banks - wide.loc["SYSTEM", "ACTIVO"]) > tol * len(wide):
            problems.append(f"sum of banks' assets {banks:,.1f} != system total {wide.loc['SYSTEM', 'ACTIVO']:,.1f}")
    return problems


def download(period: str) -> bytes:
    import requests

    y, m = map(int, period.split("-"))
    r = requests.get(URL.format(y=y, m=m), timeout=60, headers={"User-Agent": "Mozilla/5.0 (portfolio demo)"})
    r.raise_for_status()
    return r.content


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="?", help="ZIP or XLSX file")
    ap.add_argument("--download", metavar="YYYY-MM", help="download the bulletin from ASFI instead")
    ap.add_argument("--out", default="financials.csv")
    a = ap.parse_args(argv)
    if not (a.source or a.download):
        ap.error("give a file or --download YYYY-MM")
    df = parse_bulletin(download(a.download) if a.download else a.source)
    problems = check(df)
    df.to_csv(a.out, index=False)
    m = df.attrs["metadata"]
    print(f"{m.institution_type} · {m.period} · {df.institution.nunique()} institutions · "
          f"{df.line_item.nunique()} line items · {len(df):,} rows -> {a.out}")
    print("checks: OK" if not problems else "checks FAILED:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    main()

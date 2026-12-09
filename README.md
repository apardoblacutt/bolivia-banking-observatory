# Bolivia Banking Observatory

**21 years of Bolivia's banking supervisor data, turned from messy monthly ZIP bulletins into an analyst-ready database and dashboard.**

[![Live demo](https://img.shields.io/badge/▶_Live_demo-GitHub_Pages-2ea44f?style=for-the-badge)](https://apardoblacutt.github.io/bolivia-banking-observatory/)
[![Case study](https://img.shields.io/badge/Case_study-read-0969da?style=for-the-badge)](docs/case-study.md)
[![CI](https://github.com/apardoblacutt/bolivia-banking-observatory/actions/workflows/ci.yml/badge.svg)](https://github.com/apardoblacutt/bolivia-banking-observatory/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)
![Python](https://img.shields.io/badge/python-3.12-blue) ![DuckDB](https://img.shields.io/badge/DuckDB-SQL-yellow)

[![Dashboard demo](docs/demo.gif)](https://apardoblacutt.github.io/bolivia-banking-observatory/)

---

## The problem

ASFI, Bolivia's banking supervisor, publishes every bank's balance sheet, ratios and loan book every month. The catch is
the format: monthly ZIP files of spreadsheets whose layout has changed many times since 2005, split across six types of
institutions. A simple question such as *"how did my bank's NPL ratio compare with its peers over the last five years?"*
used to take days of downloading, copying and cleaning by hand.

## The solution

An automated pipeline that downloads only the new months, parses every bulletin into one standard long-format schema,
checks the accounting, and serves the result to a dashboard that compares each bank only with its peers.

## The result

| | |
|---|---|
| **30** analytical tables | **~15 million** rows |
| **Jan 2005 → Oct 2026** monthly history | **96** institutions of 6 types |
| **Weekly** unattended refresh (GitHub Actions) | **Automatic alerts** when ASFI changes a file layout |

Peer benchmarking that used to take days of spreadsheet work now takes seconds. The full system runs in production as
**Willay Banca**, a Willay Solutions product; this repository is its public demo.

---

## Architecture

```mermaid
flowchart LR
    A[ASFI website<br/>monthly ZIP bulletins] -->|new months only| B[Parser<br/>Python + openpyxl]
    C[Central Bank of Bolivia<br/>rates and FX] -->|bcb-rates-scraper| D
    B --> Q{Accounting<br/>checks}
    Q -->|pass| D[(Parquet + DuckDB<br/>30 tables)]
    Q -->|layout changed| I[GitHub issue<br/>alert]
    D --> F[CAMEL model]
    D --> S[SQL: 12 business questions]
    D --> G[Dashboard<br/>Streamlit / static HTML]
    F --> G
```

## Tech stack

`Python` · `pandas` · `DuckDB (SQL)` · `Parquet` · `openpyxl` · `Plotly` · `matplotlib` · `pytest` · `ruff` · `GitHub Actions` · `GitHub Pages`

---

## Key insights (multiple banks, data to October 2026)

1. **Growth in bolivianos, contraction in dollars.** System assets rose from Bs 226 bn (December 2019) to Bs 330 bn
   (October 2026), up 46%. Measured in US dollars at the official closing rate, they fell from USD 33.0 bn to
   USD 27.3 bn (−17%) after the mid-2026 exchange-rate reset (6.86 → 12.09 Bs/USD).
   → [`sql/05_usd_view.sql`](sql/05_usd_view.sql)
2. **The headline NPL ratio understates credit risk.** Past-due loans went from 1.8% of the portfolio (2019) to 2.8%
   (October 2026). Rescheduled or restructured loans went from 3.9% to a peak of 22.0% in December 2021 and still
   stand at 14.0%, five times the NPL ratio. → [`sql/03_rescheduled_loans.sql`](sql/03_rescheduled_loans.sql)
3. **Capital and profitability are up.** The capital adequacy ratio rose from 12.3% to 14.0% and ROE reached 17.8%.
   ROE should be decomposed before it is celebrated: the FX reset also revalued foreign-currency positions.
4. **Savers are paid much more.** The average 360-day deposit rate in bolivianos is 7.9% (December 2026), up from
   4.3% two years earlier; the whole curve has shifted up. → [`sql/08_deposit_rates.sql`](sql/08_deposit_rates.sql)
5. **Relative rankings need a size filter.** The #1 bank in the 2026 CAMEL ranking holds 0.07% of system assets: it
   scores top marks on capital and liquidity but 0/100 on efficiency. → [CAMEL notebook](notebooks/camel_methodology.ipynb)

<img src="docs/img/assets_bs_vs_usd.png" width="49%"> <img src="docs/img/npl_vs_rescheduled.png" width="49%">

## Business questions answered in SQL

Every query runs on the sample with DuckDB; its output is saved as a Markdown table in [`sql/results/`](sql/results/).

| # | Question | Query | Result |
|---|---|---|---|
| 1 | Which banks gained or lost loan market share since 2019? | [sql](sql/01_market_share.sql) | [table](sql/results/01_market_share.md) |
| 2 | How does each bank's NPL ratio compare with the peer median? | [sql](sql/02_npl_vs_peers.sql) | [table](sql/results/02_npl_vs_peers.md) |
| 3 | How big is the rescheduled portfolio next to reported NPLs? | [sql](sql/03_rescheduled_loans.sql) | [table](sql/results/03_rescheduled_loans.md) |
| 4 | How is each bank funded: demand, savings or term deposits? | [sql](sql/04_funding_mix.sql) | [table](sql/results/04_funding_mix.md) |
| 5 | What does the system look like in USD, before and after the FX reset? | [sql](sql/05_usd_view.sql) | [table](sql/results/05_usd_view.md) |
| 6 | Who grew productive vs. household lending? | [sql](sql/06_credit_mix.sql) | [table](sql/results/06_credit_mix.md) |
| 7 | Efficiency ranking: admin costs per Bs of assets | [sql](sql/07_efficiency.sql) | [table](sql/results/07_efficiency.md) |
| 8 | What does the deposit-rate curve look like vs. 12 and 24 months ago? | [sql](sql/08_deposit_rates.sql) | [table](sql/results/08_deposit_rates.md) |
| 9 | Branch coverage by region: how many municipalities are served? | [sql](sql/09_branch_coverage.sql) | [table](sql/results/09_branch_coverage.md) |
| 10 | Month-over-month deposit growth with a 3-month rolling average | [sql](sql/10_deposit_trend.sql) | [table](sql/results/10_deposit_trend.md) |
| 11 | ROE ranking at each December close, and places gained | [sql](sql/11_roe_ranking.sql) | [table](sql/results/11_roe_ranking.md) |
| 12 | CAMEL ranking rebuilt from raw indicators, in pure SQL | [sql](sql/12_camel_score.sql) | [table](sql/results/12_camel_score.md) |

SQL features used: CTEs, window functions (`rank`, `lag`, `first`, rolling `avg`), `FILTER`, `QUALIFY`, `PIVOT`, `arg_max`/`max_by`.

## CAMEL methodology

A relative ranking, the method commonly used in Bolivia to compare peer institutions, built from 13 public indicators.
It is walked through in [`notebooks/camel_methodology.ipynb`](notebooks/camel_methodology.ipynb), and implemented
twice (Python in [`observatory/camel.py`](observatory/camel.py), SQL in [`sql/12_camel_score.sql`](sql/12_camel_score.sql)).
A test checks that both match the production scores.

1. Take each year's December close (the latest month for the current year).
2. Compare only institutions of the same type.
3. Rank each indicator from best to worst by its direction (for NPLs, lower is better) and rescale to 0–100.
4. Each component (**C**apital, **A**sset quality, **M**anagement, **E**arnings, **L**iquidity) is the mean of its
   indicators; CAMEL is the simple mean of the five.

## Data model

```mermaid
erDiagram
    FINANCIALS {
        string period "YYYYMM"
        string institution "3-letter code or SYSTEM"
        string statement "balance_sheet / income_statement"
        string line_item "English"
        string line_item_es "as published"
        int    level
        float  value_thousand_bs
    }
    RATIOS {
        string period
        string institution
        string ratio_key "roe, npl, car..."
        float  value
    }
    CAMEL {
        int    year
        string institution
        string component "C A M E L"
        string indicator_key
        float  value
        float  score "0-100"
    }
    INSTITUTIONS {
        string institution PK
        string name
    }
    FX {
        string period PK
        float  fx_close
    }
    INSTITUTIONS ||--o{ FINANCIALS : ""
    INSTITUTIONS ||--o{ RATIOS : ""
    INSTITUTIONS ||--o{ CAMEL : ""
    FX ||--o{ FINANCIALS : "period"
```

Every ASFI report shares the same long format (`period, institution, item, value`), so one query pattern serves the
balance sheet, ratios, loan book, deposits and branches. Full dictionary: [`data/README.md`](data/README.md).

## Run it in one command

```bash
git clone https://github.com/apardoblacutt/bolivia-banking-observatory && cd bolivia-banking-observatory
make demo     # installs requirements, runs the 12 queries, builds the dashboard, serves it at http://localhost:8000
```

Other targets: `make sql`, `make test`, `make lint`, `make html`, `make notebooks`.

Parse a real bulletin straight from the supervisor's website:

```bash
python -m observatory.asfi_parser --download 2026-10 --out financials_202610.csv
# BANCOS MULTIPLES · 202610 · 13 institutions · 307 line items · 4,147 rows -> financials_202610.csv
# checks: OK
```

## Repository structure

```
├── data/sample/              # All multiple banks, Jan 2019 → Oct 2026 (Parquet, 1.1 MB)
├── observatory/
│   ├── asfi_parser.py        # Simplified parser for ONE ASFI bulletin + accounting checks
│   ├── camel.py              # CAMEL scoring
│   ├── db.py                 # DuckDB views over the sample
│   └── run_sql.py            # runs sql/*.sql and writes sql/results/
├── sql/                      # 12 business questions (+ results/)
├── notebooks/                # CAMEL methodology, exploratory analysis
├── site/                     # dashboard template and build script
├── docs/                     # GitHub Pages (index.html), case study, images
└── tests/                    # pytest: parser on a real bulletin, every query, CAMEL parity
```

## Demo vs. private product

| In this repository | Private (Willay Banca) |
|---|---|
| All multiple banks, 2019–2026 | 96 institutions of 6 types since 2005 |
| Parser for one bulletin type, current layout | Parsers for 30 report types and every layout since 2005 |
| CAMEL methodology and code | Weekly automated pipeline with layout alerts |
| Static HTML dashboard | Full Streamlit app, news monitoring, client access |

All data is public information from ASFI and the Central Bank of Bolivia.

## Next steps

- An early-warning model of credit deterioration (logistic regression on CAMEL components and macro variables).
- A monthly one-page PDF briefing generated from the same queries.
- Extend the public demo to cooperatives and microfinance institutions.

---

**Adrian Pardo** · Data Analyst · [LinkedIn](https://www.linkedin.com/in/adrianpardoblacutt/) · [adrianpardo020@gmail.com](mailto:adrianpardo020@gmail.com)

<sub>Built at Willay Solutions — demo version.</sub>

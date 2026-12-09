# Case study: Bolivia Banking Observatory

**Role:** sole developer and analyst (data engineering, modelling, dashboard), at Willay Solutions.
**Timeline:** 2026, built iteratively; the private version runs in production as *Willay Banca*.

## Context

Analysts at banks, brokers and consultancies in Bolivia benchmark institutions against their peers every month:
market share, credit quality, funding, profitability. The source is always the same, the monthly statistical bulletins
of the banking supervisor (ASFI), and the work is always manual: download dozens of ZIP files, open the spreadsheets,
copy the right rows, fix the units, repeat for every month of history you need.

## Goal

One trusted, always-current database of the regulated financial system, and a dashboard that answers the usual
peer-comparison questions in seconds, for people who don't write code.

## What made it hard

| Challenge | How it was solved |
|---|---|
| **Layouts change.** The same report has had several column and header layouts since 2005, and banks merged, converted or exited (for example Banco Fassil, intervened in 2023). | A parser that locates the header row and the title block instead of fixed cell positions, plus a catalog of institution codes over time. When a new file doesn't match a known layout, the pipeline opens a GitHub issue instead of loading bad data. |
| **Units change.** Some subsystems were published "in bolivianos", others "in thousands of bolivianos". | The unit is read from the title block of every file and everything is stored in thousands of bolivianos. |
| **Definitions change.** ASFI moved term deposits between "public" and "state-owned companies" in 2023–2024. | Deposits are defined as the sum of both lines, so the series stays comparable. |
| **Trust.** A dashboard is useless if one number is wrong. | Accounting checks on every load (assets = liabilities + equity for every bank, banks add up to the system total) and a quality-control table per run. |
| **Currency.** In June 2026 the official exchange rate moved from 6.86 to about 12 Bs/USD. | The official rate is scraped from the Central Bank ([bcb-rates-scraper](https://github.com/apardoblacutt/bcb-rates-scraper)) and every balance can be shown in both currencies. |

## Approach

1. **Extract:** an incremental downloader requests only months not yet stored (four parallel workers, polite pauses).
2. **Transform:** every report is melted into one long schema (`period, institution, line_item, value`), which keeps one query pattern for 30 different reports.
3. **Load:** Parquet files queried with DuckDB: no database server, fast enough for ~15 million rows on a laptop.
4. **Model:** a CAMEL peer ranking from 13 public indicators (see the [methodology notebook](../notebooks/camel_methodology.ipynb)).
5. **Serve:** a Streamlit app for clients; for this public demo, a single static HTML file on GitHub Pages.
6. **Automate:** GitHub Actions runs the pipeline every Tuesday and on demand from a button in the dashboard.

## Results

- 30 analytical tables, ~15 million rows, January 2005 to October 2026, 96 institutions of six types.
- Weekly refresh with no manual steps; structure changes are flagged automatically.
- Peer benchmarking that used to take days of spreadsheet work now takes seconds.
- Findings such as the gap between the reported NPL ratio (2.8%) and rescheduled loans (14% of the portfolio) are
  visible at a glance; they are hard to see when each month lives in a separate file.

## What I would do next

- An early-warning model of credit deterioration using CAMEL components and macro variables.
- An automatically generated monthly PDF briefing.
- Data contracts (schema tests) for each ASFI report, so layout changes are caught before parsing.

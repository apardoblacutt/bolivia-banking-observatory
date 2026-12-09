# Sample data

All **multiple banks** (*bancos múltiples*), **January 2019 → October 2026**, monthly unless noted. Amounts are in
**thousands of bolivianos** unless the column says otherwise. `SYSTEM` = total of multiple banks as published by the
supervisor (or, for the loans-by-type, sector and region tables, the sum of the banks in the file).

| File | Grain | Main columns |
|---|---|---|
| `financials.parquet` | period × institution × line item | `statement`, `line_item` (English), `line_item_es` (as published), `level`, `line_order`, `value_thousand_bs` |
| `ratios.parquet` | period × institution × ratio | `ratio_key` (`roe`, `npl`, `car`, `liquidity`, …), `ratio`, `value` (fraction: 0.028 = 2.8%) |
| `camel.parquet` | year × institution × indicator | `component`, `indicator_key`, `value`, `direction`, `rank`, `score` (0–100). Keys starting with `_` are component and CAMEL scores |
| `loans_by_type.parquet` | quarter × institution × credit type | `credit_type` (Corporate, SME, Microcredit, Housing, Consumer), `value_thousand_bs` |
| `loans_by_sector.parquet` | quarter × institution × sector | `sector` (borrower's economic activity), `value_thousand_bs` |
| `loans_by_region.parquet` | period × institution × region | `nonperforming_thousand_bs`, `gross_loans_thousand_bs` |
| `branches.parquet` | quarter × institution × municipality | `region`, `municipality_key`, `municipality`, `service_points` (excludes ATMs) |
| `bcb_rates.parquet` | period × institution × rate | `currency` (BOB/USD), `side` (lending/deposit), `rate_type`, `rate_pct`, `days_averaged` |
| `fx.parquet` | period | `fx_close`, `fx_avg` (Bs per USD, official rate) |
| `institutions.csv` | institution | `name`, `institution_type` |

**Sources:** Autoridad de Supervisión del Sistema Financiero (ASFI), monthly statistical bulletins;
Banco Central de Bolivia (BCB), daily interest-rate files and official exchange rates. Public information.

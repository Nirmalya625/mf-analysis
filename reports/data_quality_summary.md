# Data Quality Summary (Day 1)

## Datasets

| Dataset | Rows | Cols |
|---|---|---|
| 01_fund_master | 40 | 15 |
| 02_nav_history | 46000 | 3 |
| 03_aum_by_fund_house | 90 | 5 |
| 04_monthly_sip_inflows | 48 | 6 |
| 05_category_inflows | 144 | 3 |
| 06_industry_folio_count | 21 | 6 |
| 07_scheme_performance | 40 | 19 |
| 08_investor_transactions | 32778 | 13 |
| 09_portfolio_holdings | 322 | 8 |
| 10_benchmark_indices | 8050 | 3 |

## Anomalies

- `01_fund_master`: constant columns ['min_sip_amount']
- `04_monthly_sip_inflows`: nulls -> yoy_growth_pct=12
- `09_portfolio_holdings`: constant columns ['portfolio_date']

## AMFI Code Validation

- fund_master codes: 40 | nav_history codes: 40
- In master but NOT in nav_history: 0 []
- In nav_history but NOT in master: 0 []
- Duplicate codes in fund_master: 0

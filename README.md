# Mutual Fund Analysis

Indian mutual fund analytics: ingestion (CSV + live AMFI/mfapi.in NAV), SQL, EDA, dashboard.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
Drop the 10 provided CSVs into `data/raw/`, then:
```bash
python data_ingestion.py     # load, profile, validate AMFI codes
python live_nav_fetch.py     # fetch live NAV from mfapi.in
```
Outputs: `data/raw/nav_*.csv`, `reports/data_quality_summary.md`

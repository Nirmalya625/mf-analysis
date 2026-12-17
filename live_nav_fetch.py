"""Fetch live NAV history from mfapi.in and save as raw CSVs."""
import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://api.mfapi.in/mf/{code}"
RAW_DIR = Path(__file__).parent / "data" / "raw"

SCHEMES = {
    125497: "HDFC Top 100 Direct",
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def fetch_nav(code: int, retries: int = 3, timeout: int = 30) -> tuple[dict, pd.DataFrame]:
    """Return (meta, nav_df) for an AMFI scheme code."""
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(BASE_URL.format(code=code), timeout=timeout)
            r.raise_for_status()
            payload = r.json()
            break
        except (requests.RequestException, ValueError) as e:
            last_err = e
            time.sleep(2 * attempt)
    else:
        raise RuntimeError(f"Failed to fetch {code}: {last_err}")

    meta = payload.get("meta", {})
    df = pd.DataFrame(payload.get("data", []))
    if df.empty:
        raise ValueError(f"No NAV data returned for {code}")
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["date", "nav"]).sort_values("date").reset_index(drop=True)
    df.insert(0, "scheme_code", int(meta.get("scheme_code", code)))
    df.insert(1, "scheme_name", meta.get("scheme_name", SCHEMES.get(code, "")))
    return meta, df


def master_names() -> dict[int, str]:
    """amfi_code -> scheme_name from 01_fund_master.csv (if present), for sanity checks."""
    for f in RAW_DIR.glob("*fund_master*.csv"):
        m = pd.read_csv(f)
        return dict(zip(m["amfi_code"].astype(int), m["scheme_name"]))
    return {}


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    names = master_names()
    frames = []
    for code, label in SCHEMES.items():
        try:
            meta, df = fetch_nav(code)
        except Exception as e:  # keep going on single-scheme failure
            print(f"[FAIL] {code} {label}: {e}")
            continue
        if code in names and names[code].split(" - ")[0].split()[0].lower() not in df["scheme_name"].iloc[0].lower():
            print(f"[WARN] {code}: master says '{names[code]}' but API says '{df['scheme_name'].iloc[0]}'")
        out = RAW_DIR / f"nav_{code}.csv"
        df.to_csv(out, index=False)
        frames.append(df)
        print(f"[OK] {code} {label}: {len(df)} rows "
              f"{df['date'].min().date()} -> {df['date'].max().date()} | "
              f"{meta.get('fund_house')} | {meta.get('scheme_category')} -> {out.name}")
        time.sleep(0.5)  # be polite to the API

    if frames:
        combined = pd.concat(frames, ignore_index=True)
        combined.to_csv(RAW_DIR / "nav_live_all.csv", index=False)
        print(f"Combined: {len(combined)} rows -> nav_live_all.csv")


if __name__ == "__main__":
    main()

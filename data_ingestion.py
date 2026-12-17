"""Load all raw CSVs, profile them, explore fund master, validate AMFI codes."""
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).parent / "data" / "raw"
REPORT = Path(__file__).parent / "reports" / "data_quality_summary.md"

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)


def load_all() -> dict[str, pd.DataFrame]:
    """Load every CSV in data/raw (excluding live nav_<code>.csv fetches)."""
    files = sorted(p for p in RAW_DIR.glob("*.csv")
                   if not (p.stem.startswith("nav_") and p.stem[4:].isdigit())
                   and p.stem != "nav_live_all")
    if not files:
        raise SystemExit(f"No CSVs found in {RAW_DIR}. Copy the 10 datasets there first.")
    data = {}
    for f in files:
        try:
            data[f.stem] = pd.read_csv(f, low_memory=False)
        except UnicodeDecodeError:
            data[f.stem] = pd.read_csv(f, low_memory=False, encoding="latin-1")
    print(f"Loaded {len(data)} datasets: {list(data)}")
    return data


def profile(data: dict[str, pd.DataFrame]) -> list[str]:
    """Print shape/dtypes/head and collect anomalies."""
    notes = []
    for name, df in data.items():
        print(f"\n{'=' * 80}\n{name}\n{'=' * 80}")
        print("shape:", df.shape)
        print("\ndtypes:\n", df.dtypes)
        print("\nhead:\n", df.head())

        nulls = df.isna().sum()
        nulls = nulls[nulls > 0]
        if not nulls.empty:
            notes.append(f"`{name}`: nulls -> " + ", ".join(f"{c}={n}" for c, n in nulls.items()))
        dups = int(df.duplicated().sum())
        if dups:
            notes.append(f"`{name}`: {dups} fully duplicated rows")
        for c in df.columns:
            if df[c].dtype == object and any(k in c.lower() for k in ("date", "nav", "amount", "aum")):
                notes.append(f"`{name}.{c}`: stored as text, needs parsing")
        const = [c for c in df.columns if df[c].nunique(dropna=False) == 1]
        if const:
            notes.append(f"`{name}`: constant columns {const}")
    return notes


def find_col(df: pd.DataFrame, *keys: str) -> str | None:
    for c in df.columns:
        if all(k in c.lower() for k in keys):
            return c
    return None


def find_df(data: dict, *keys: str):
    for name, df in data.items():
        if all(k in name.lower() for k in keys):
            return name, df
    return None, None


def explore_fund_master(master: pd.DataFrame) -> None:
    print(f"\n{'=' * 80}\nFUND MASTER EXPLORATION\n{'=' * 80}")
    for label, keys in {
        "fund houses": ("house",) if find_col(master, "house") else ("amc",),
        "categories": ("category",),
        "sub-categories": ("sub",),
        "risk grades": ("risk",),
    }.items():
        col = find_col(master, *keys)
        if col is None:
            print(f"\n[{label}] column not found")
            continue
        vals = master[col].dropna().unique()
        print(f"\n[{label}] column='{col}' unique={len(vals)}")
        print(sorted(map(str, vals)))

    code_col = find_col(master, "code")
    if code_col:
        s = master[code_col].astype(str)
        print(f"\nAMFI code: col='{code_col}', length distribution:\n{s.str.len().value_counts().to_dict()}")
        print("Note: AMFI scheme codes are numeric IDs (typically 5-6 digits); "
              "each plan/option (Direct/Regular, Growth/IDCW) has its own code.")


def validate_amfi(master: pd.DataFrame, nav: pd.DataFrame, notes: list[str]) -> str:
    m_col, n_col = find_col(master, "code"), find_col(nav, "code")
    if not m_col or not n_col:
        return "Could not locate scheme-code columns in fund_master / nav_history."
    m_codes = set(master[m_col].dropna().astype(str).str.strip())
    n_codes = set(nav[n_col].dropna().astype(str).str.strip())
    missing = sorted(m_codes - n_codes)
    orphan = sorted(n_codes - m_codes)
    dup_master = int(master[m_col].duplicated().sum())

    msg = (f"- fund_master codes: {len(m_codes)} | nav_history codes: {len(n_codes)}\n"
           f"- In master but NOT in nav_history: {len(missing)} {missing[:20]}\n"
           f"- In nav_history but NOT in master: {len(orphan)} {orphan[:20]}\n"
           f"- Duplicate codes in fund_master: {dup_master}")
    print(f"\n{'=' * 80}\nAMFI VALIDATION\n{'=' * 80}\n{msg}")
    return msg


def write_report(data, notes, validation: str) -> None:
    REPORT.parent.mkdir(exist_ok=True)
    lines = ["# Data Quality Summary (Day 1)\n", "## Datasets\n",
             "| Dataset | Rows | Cols |", "|---|---|---|"]
    lines += [f"| {n} | {d.shape[0]} | {d.shape[1]} |" for n, d in data.items()]
    lines += ["\n## Anomalies\n"] + ([f"- {n}" for n in notes] or ["- None detected"])
    lines += ["\n## AMFI Code Validation\n", validation, ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport written -> {REPORT}")


def main() -> None:
    data = load_all()
    notes = profile(data)
    _, master = find_df(data, "fund", "master")
    _, nav = find_df(data, "nav")
    validation = "fund_master or nav_history not found by filename."
    if master is not None:
        explore_fund_master(master)
        if nav is not None:
            validation = validate_amfi(master, nav, notes)
    write_report(data, notes, validation)


if __name__ == "__main__":
    main()

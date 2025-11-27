#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
US Trade Downloader (EXPORT + IMPORT) + Auto-Plot Pipeline Runner
-----------------------------------------------------------------
This is the US analogue of jp_pull_and_run_pipeline.py.

What it does
------------
1. Downloads U.S. HS6 (8806-series) EXPORT **and** IMPORT data
   from the U.S. Census IntlTrade Timeseries HS API.

2. Normalizes EXPORT / IMPORT into a single long dataset with:
      - flow ∈ {"EXPORT","IMPORT"}
      - hs6, year, month
      - CTY_CODE, CTY_NAME
      - GEN_VAL_MO, QTY_1_MO, QTY_2_MO, SHIPWT_MO
      - QTY_1_FLAG, QTY_2_FLAG, UNIT_QY1, UNIT_QY2

3. Saves:
      us_trade_export_import_8806_monthly.csv
   in your drone-export-us repo folder.

4. Automatically runs:
      us_full_hs10_plot_script.py
   which in turn generates all US plots.
"""

from __future__ import annotations

import sys
import time
import requests
import pandas as pd
import subprocess
from pathlib import Path

# ================================================================
# 0. CONFIG
# ================================================================
BASE_URL_EXPORT = "https://api.census.gov/data/timeseries/intltrade/exports/hs"
BASE_URL_IMPORT = "https://api.census.gov/data/timeseries/intltrade/imports/hs"
API_KEY = "de9c2d35c7d7c92a463d476146032bf50c413702"

# Mirror JP script style: TRADE_TYPES dict
TRADE_TYPES = {
    "EXPORT": BASE_URL_EXPORT,
    "IMPORT": BASE_URL_IMPORT,
}

# 8806 HS6 list (drones, by MTOW)
HS6_LIST = [
    "8806100000", "8806210000", "8806220000", "8806230000", "8806240000",
    "8806290000", "8806910000", "8806920000", "8806930000", "8806940000", "8806990000",
]

# Years you care about (inclusive)
YEARS = [2022, 2023, 2024, 2025]

# Canonical numeric vars expected by us_full_hs10_plot_script.py
CANON_NUMERIC_VARS = ["GEN_VAL_MO", "QTY_1_MO", "QTY_2_MO"]

# Aggregate / region CTY_NAMEs to drop (keep only country rows)
AGGREGATE_CTYNAMES = [
    "TOTAL FOR ALL COUNTRIES",
    "USMCA (NAFTA)",
    "OECD",
    "NATO",
    "APEC",
    "NORTH AMERICA",
    "CENTRAL AMERICA",
    "SOUTH AMERICA",
    "ASIA",
    "AFRICA",
    "EUROPEAN UNION",
    "EUROPE",
    "EURO AREA",
    "PACIFIC RIM COUNTRIES",
    "CAFTA-DR",
    "TWENTY LATIN AMERICAN REPUBLICS",
    "LAFTA",
    "CACM",
    "ASEAN",
    "AUSTRALIA AND OCEANIA",
]

# Output location (same as JP script convention)
BASE_DIR = Path(
    "~/Library/Mobile Documents/com~apple~CloudDocs/github/drone-export-us"
).expanduser()
BASE_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = BASE_DIR / "us_trade_export_import_8806_monthly.csv"


# ================================================================
# 1. FETCH ONE (flow, hs6, year, month)
# ================================================================
def fetch_month(flow: str, base_url: str, hs6: str, year: int, month: int) -> pd.DataFrame | None:
    """
    Fetch a single slice: (flow, hs6, year, month) from Census.

    Returns:
        - DataFrame with canonical columns if data exist
        - None if there's genuinely no data or an error.
    """

    flow = flow.upper()
    if flow not in {"EXPORT", "IMPORT"}:
        raise ValueError(f"flow must be EXPORT or IMPORT, got {flow}")

    # ----------------------------------------------------------------
    # Set per-flow "get" variables and commodity parameter
    # ----------------------------------------------------------------
    if flow == "EXPORT":
        # EXPORT: use QTY_1_MO / QTY_2_MO + their flags and units
        get_vars = [
            "CTY_CODE", "CTY_NAME",
            "ALL_VAL_MO",
            "QTY_1_MO", "QTY_2_MO",
            "QTY_1_MO_FLAG", "QTY_2_MO_FLAG",
            "UNIT_QY1", "UNIT_QY2",
        ]
        params = {
            "get": ",".join(get_vars),
            "COMM_LVL": "HS10",
            "E_COMMODITY": hs6,
            "YEAR": str(year),
            "MONTH": f"{month:02d}",
            "key": API_KEY,
        }
    else:  # IMPORT
        # IMPORT: use CON_QY1_MO / CON_QY2_MO + their flags and units
        get_vars = [
            "CTY_CODE", "CTY_NAME",
            "CON_VAL_MO",
            "CON_QY1_MO", "CON_QY2_MO",
            "CON_QY1_MO_FLAG", "CON_QY2_MO_FLAG",
            "UNIT_QY1", "UNIT_QY2",
        ]
        params = {
            "get": ",".join(get_vars),
            "COMM_LVL": "HS10",
            "I_COMMODITY": hs6,
            "YEAR": str(year),
            "MONTH": f"{month:02d}",
            "key": API_KEY,
        }

    r = requests.get(base_url, params=params)

    # 204 / non-200 → treat as no data for this slice
    if r.status_code != 200:
        return None

    text = r.text.strip()
    if not text.startswith("["):
        # Some API errors come back as an object rather than list-of-lists
        return None

    data = r.json()
    if not isinstance(data, list) or len(data) < 2:
        # header only or unexpected
        return None

    header = data[0]
    rows = data[1:]

    df = pd.DataFrame(rows, columns=header)

    # Drop duplicate columns (Census sometimes repeats YEAR/MONTH/commodity)
    df = df.loc[:, ~df.columns.duplicated()]

    # ------------------------------------------------------------
    # Normalize to canonical numeric names
    # ------------------------------------------------------------
    # Ensure all canonical numeric vars exist
    for col in CANON_NUMERIC_VARS:
        if col not in df.columns:
            df[col] = pd.NA

    # Unified flag columns (we'll map per-flow below)
    if "QTY_1_FLAG" not in df.columns:
        df["QTY_1_FLAG"] = pd.NA
    if "QTY_2_FLAG" not in df.columns:
        df["QTY_2_FLAG"] = pd.NA

    # Ensure UNIT_QY1 / UNIT_QY2 exist for both flows
    if "UNIT_QY1" not in df.columns:
        df["UNIT_QY1"] = pd.NA
    if "UNIT_QY2" not in df.columns:
        df["UNIT_QY2"] = pd.NA

    if flow == "EXPORT":
        # Map value/weight into canonical columns
        if "ALL_VAL_MO" in df.columns:
            df["CON_VAL_MO"] = df["ALL_VAL_MO"]

        # QTY_1_MO and QTY_2_MO are already export quantities
        # Just keep them in place as QTY_1_MO / QTY_2_MO

        # Map flags into unified columns
        if "QTY_1_MO_FLAG" in df.columns:
            df["QTY_1_FLAG"] = df["QTY_1_MO_FLAG"]
        if "QTY_2_MO_FLAG" in df.columns:
            df["QTY_2_FLAG"] = df["QTY_2_MO_FLAG"]

    else:  # IMPORT
        # Value already GEN_VAL_MO

        # Map consumption quantities into canonical QTY_1_MO / QTY_2_MO
        if "CON_QY1_MO" in df.columns:
            df["QTY_1_MO"] = df["CON_QY1_MO"]
        if "CON_QY2_MO" in df.columns:
            df["QTY_2_MO"] = df["CON_QY2_MO"]

        # Map flags into unified columns
        if "CON_QY1_MO_FLAG" in df.columns:
            df["QTY_1_FLAG"] = df["CON_QY1_MO_FLAG"]
        if "CON_QY2_MO_FLAG" in df.columns:
            df["QTY_2_FLAG"] = df["CON_QY2_MO_FLAG"]

    # If nothing numeric is present, treat as no data
    if df[["CON_VAL_MO", "QTY_1_MO"]].isna().all(axis=1).all():
        return None

    # Attach identifiers in the same style as JP pipeline
    df["flow"] = flow
    df["hs6"] = hs6
    df["year"] = year
    df["month"] = month

    return df


# ================================================================
# 2. LOOP OVER FLOWS (like JP)
# ================================================================
def main() -> int:
    frames: list[pd.DataFrame] = []

    for flow, base_url in TRADE_TYPES.items():
        print(f"\n=== 📦 Fetching US {flow} ===")

        for year in YEARS:
            for month in range(1, 13):
                for hs6 in HS6_LIST:
                    try:
                        df = fetch_month(flow, base_url, hs6, year, month)
                        if df is not None and not df.empty:
                            frames.append(df)
                            print(f"[OK] {flow} {year}-{month:02d} HS {hs6}")
                        else:
                            print(f"[NO DATA] {flow} {year}-{month:02d} HS {hs6}")
                    except Exception as e:
                        # Non-fatal; just log and continue
                        print(f"[ERR] {flow} {year}-{month:02d} HS {hs6}: {e}")
                    # Be polite to the API
                    time.sleep(0.1)

    if not frames:
        print("❌ No US data at all – aborting.")
        return 1

    df_all = pd.concat(frames, ignore_index=True)

    # Drop aggregate / region rows (keep only country-level CTY_NAME)
    if "CTY_NAME" in df_all.columns:
        df_all = df_all[~df_all["CTY_NAME"].isin(AGGREGATE_CTYNAMES)].copy()

    # Coerce numeric for numeric vars only
    for col in CANON_NUMERIC_VARS + ["year", "month"]:
        if col in df_all.columns:
            df_all[col] = pd.to_numeric(df_all[col], errors="coerce")

    # Keep only what we need + sort in JP-style order
    keep_cols = [
        "flow",
        "year",
        "month",
        "hs6",
        "CTY_CODE",
        "CTY_NAME",
        "CON_VAL_MO",
        "QTY_1_MO",
        "QTY_2_MO",
        "QTY_1_FLAG",
        "QTY_2_FLAG",
        "UNIT_QY1",
        "UNIT_QY2",
    ]
    # Restrict to existing columns (defensive)
    keep_cols = [c for c in keep_cols if c in df_all.columns]

    df_all = df_all[keep_cols].sort_values(
        ["flow", "year", "month", "CTY_CODE", "hs6"]
    )

    print(f"\n💾 Saving US combined trade file to {OUTPUT_FILE}")
    df_all.to_csv(OUTPUT_FILE, index=False)
    print("✅ US trade CSV saved.")

    # ============================================================
    # 3. Run downstream visualization pipeline
    # ============================================================
    print("\n🚀 Running us_full_hs10_plot_script.py ...")
    try:
        result = subprocess.run(
            ["python", str(BASE_DIR / "us_full_hs10_plot_script.py")],
            capture_output=True,
            text=True,
        )
        print(result.stdout)
        print(result.stderr)
    except Exception as e:
        print("❌ Failed to run us_full_hs10_plot_script.py")
        print(e)
        return 1

    print("🎉 All U.S. plots generated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

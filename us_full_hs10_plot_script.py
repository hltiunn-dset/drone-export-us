#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
US Full Trade Visualization Pipeline (EXPORT + IMPORT)
Equivalent to jp_full_hs10_plot_script.py

Steps:
 1. Load us_trade_export_import_8806_monthly.csv
 2. Convert HS6 → HS10-style + add (US_Group, NATO_Class, MTOW)
 3. Create qtr, period
 4. Split EXPORT / IMPORT
 5. Save:
       US_cleaned_export_by_hs10.csv
       US_cleaned_import_by_hs10.csv
 6. Run:
       us_plot_01_to_02.py
       us_plot_03_to_06.py
"""

import pandas as pd
from pathlib import Path
import subprocess

BASE_DIR = Path(
    "~/Library/Mobile Documents/com~apple~CloudDocs/github/drone-export-us"
).expanduser()

INPUT_FILE = BASE_DIR / "us_trade_export_import_8806_monthly.csv"

OUT_EXPORT = BASE_DIR / "US_cleaned_export_by_hs10.csv"
OUT_IMPORT = BASE_DIR / "US_cleaned_import_by_hs10.csv"

ENC = "utf-8-sig"

# ================================================================
# 1. HS6 → HS10-style mapping (U.S. only reports HS6)
# ================================================================
def format_hs6_to_hs10(hs):
    hs = str(hs)
    return f"{hs[0:4]}.{hs[4:6]}.00.00"

hs10_group_class_map_us = {
    "8806.10.00.00": ("Group 5","Class III", ">150kg large UAV"),
    "8806.21.00.00": ("Group 1","Class I","≤250g"),
    "8806.22.00.00": ("Group 1","Class I","250g–7kg"),
    "8806.23.00.00": ("Group 2","Class I","7–25kg"),
    "8806.24.00.00": ("Group 3","Class II","25–150kg"),
    "8806.29.00.00": ("Group 4/5","Class III",">150kg"),
    "8806.91.00.00": ("Group 1","Class I","≤250g"),
    "8806.92.00.00": ("Group 1","Class I","250g–7kg"),
    "8806.93.00.00": ("Group 2","Class I","7–25kg"),
    "8806.94.00.00": ("Group 3","Class II","25–150kg"),
    "8806.99.00.00": ("Group 4/5","Class III",">150kg"),
}

def us_map_tuple(hs10):
    return hs10_group_class_map_us.get(hs10, (None,None,None))

# ================================================================
# 2. Month → QTR → Period
# ================================================================
def to_qtr(year, month):
    q = (month - 1)//3 + 1
    return f"{year} Q{q}"

def to_period(qtr):
    y, q = qtr.split()
    if q.endswith("1") or q.endswith("2"):
        return f"{y} H1"
    return f"{y} H2"

# ================================================================
# 3. Load
# ================================================================
print(f"📂 Loading U.S. trade file: {INPUT_FILE}")
df = pd.read_csv(INPUT_FILE, dtype=str)

# Convert numeric
for col in ["CON_VAL_MO","QTY_1_MO","QTY_2_MO","year","month"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["hs10"] = df["hs6"].apply(format_hs6_to_hs10)

# ================================================================
# 4. Classifications
# ================================================================
df[["US_Group","NATO_Class","MTOW"]] = df["hs10"].apply(
    lambda x: pd.Series(us_map_tuple(x))
)

df["country"] = df["CTY_NAME"]
df["Quanity"] = df["QTY_1_MO"]
df["Value_USD"] = df["CON_VAL_MO"]

df["qtr"] = df.apply(lambda r: to_qtr(int(r["year"]), int(r["month"])), axis=1)
df["period"] = df["qtr"].apply(to_period)

df["is_reexport"] = False

# ================================================================
# 5. Split EXPORT / IMPORT
# ================================================================
df_export = df[df["flow"]=="EXPORT"].copy()
df_import = df[df["flow"]=="IMPORT"].copy()

keep_cols = [
    "qtr","period","country","hs10",
    "US_Group","NATO_Class","MTOW",
    "Quanity","Value_USD","is_reexport"
]

df_export = df_export[keep_cols]
df_import = df_import[keep_cols]

print(f"EXPORT rows: {len(df_export)}")
print(f"IMPORT rows: {len(df_import)}")

df_export.to_csv(OUT_EXPORT, index=False, encoding=ENC)
df_import.to_csv(OUT_IMPORT, index=False, encoding=ENC)

print(f"💾 Saved: {OUT_EXPORT}")
print(f"💾 Saved: {OUT_IMPORT}")

# ================================================================
# 6. Run U.S. plot scripts
# ================================================================
def run_plot(script, flow):
    cmd = ["python", str(BASE_DIR / script), flow]
    print("▶", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout)
    print(r.stderr)

print("\n===== GENERATING EXPORT PLOTS =====")
run_plot("us_plot_01_to_02.py","EXPORT")
run_plot("us_plot_03_to_06.py","EXPORT")

print("\n===== GENERATING IMPORT PLOTS =====")
run_plot("us_plot_01_to_02.py","IMPORT")
run_plot("us_plot_03_to_06.py","IMPORT")

print("\n🎉 ALL U.S. PLOTS COMPLETED")

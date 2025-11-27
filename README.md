# U.S. Drone Trade (HS 8806) – Data & Plotting Pipeline

This project pulls **U.S. monthly export and import data for HS 8806 (unmanned aircraft / drones)** from the U.S. Census International Trade *Timeseries HS* API and produces a set of cleaned CSVs and publication‑ready PNG plots.

It is the U.S. analogue of the Japan pipeline you already use.

---

## Contents

This repo is organized around four core scripts:

- `us_pull_and_run_pipeline.py`  
  End‑to‑end pipeline runner.  
  1. Calls the U.S. Census API for HS6 codes under **8806** for both **EXPORT** and **IMPORT**, years 2022–2025.  
  2. Normalizes all responses into a single long CSV:
     - `us_trade_export_import_8806_monthly.csv`  
       with columns such as:
       - `flow` (`"EXPORT"` or `"IMPORT"`)
       - `year`, `month`
       - `hs6`
       - `CTY_CODE`, `CTY_NAME` (country)
       - `CON_VAL_MO`, `QTY_1_MO`, `QTY_2_MO` (numeric trade fields)
  3. Drops region‑aggregate rows (e.g., “EUROPEAN UNION”) so only **country‑level** flows remain.
  4. Saves the CSV to the base directory and then automatically calls:
     - `us_full_hs10_plot_script.py`

- `us_full_hs10_plot_script.py`  
  Intermediate transformation + master plot driver.  
  1. Reads:
     - `us_trade_export_import_8806_monthly.csv`
  2. Converts HS6 → HS10‑style codes, then attaches:
     - `US_Group` (U.S. drone Group 1–5)
     - `NATO_Class` (Class I / II / III)
     - `MTOW` (weight band text, e.g., “7–25kg”)
  3. Derives **quarter** and **half‑year period**:
     - `qtr` = `YYYY Qn`  
     - `period` = `YYYY H1` / `YYYY H2`
  4. Splits data into **EXPORT** and **IMPORT** subsets and saves:
     - `US_cleaned_export_by_hs10.csv`
     - `US_cleaned_import_by_hs10.csv`
  5. Calls the plotting scripts:
     - `us_plot_01_to_02.py` (for EXPORT and IMPORT)
     - `us_plot_03_to_06.py` (for EXPORT and IMPORT)

- `us_plot_01_to_02.py`  
  Generates **Plot 01** and **Plot 02** for a given flow.

  **Inputs**
  - Run with:
    - `python us_plot_01_to_02.py EXPORT`
    - `python us_plot_01_to_02.py IMPORT`
  - Reads:
    - `US_cleaned_export_by_hs10.csv` or  
    - `US_cleaned_import_by_hs10.csv`

  **Outputs (PNG, saved under `plot/`)**
  For each of the following category columns:
  - `hs10`
  - `US_Group`
  - `NATO_Class`

  It produces:
  1. **Plot 01 – Stacked bar counts by quarter**
     - `US_<FLOW>_01_Counts_total_<category>.png`
     - `US_<FLOW>_01_Counts_top_<category>.png`
  2. **Plot 02 – Share (%) by quarter**
     - `US_<FLOW>_02_Share_total_<category>.png`
     - `US_<FLOW>_02_Share_top_<category>.png`

- `us_plot_03_to_06.py`  
  Generates **Plot 03–04** (by quarter) and **Plot 05–06** (by half‑year period) for a given flow.

  **Inputs**
  - Run with:
    - `python us_plot_03_to_06.py EXPORT`
    - `python us_plot_03_to_06.py IMPORT`
  - Reads:
    - `US_cleaned_export_by_hs10.csv` or  
    - `US_cleaned_import_by_hs10.csv`

  **Outputs (PNG, saved under `plot/`)**
  For each of `hs10`, `US_Group`, and `NATO_Class`:

  3. **Plot 03 – Value (USD) by quarter**  
     - `US_<FLOW>_03_Value_<category>.png`
  4. **Plot 04 – Value share (%) by quarter**  
     - `US_<FLOW>_04_ValuePct_<category>.png`
  5. **Plot 05 – Units by half‑year period**  
     - `US_<FLOW>_05_Units_<category>.png`
  6. **Plot 06 – Unit share (%) by half‑year period**  
     - `US_<FLOW>_06_UnitsPct_<category>.png`

All PNGs are created under a common `plot/` directory in the base path (see below).

---

## Directory Layout & Paths

By default, all scripts assume the same **base directory**:

```text
~/Library/Mobile Documents/com~apple~CloudDocs/github/drone-export-us/
```

Within that directory, you will eventually have:

```text
drone-export-us/
├── us_pull_and_run_pipeline.py
├── us_full_hs10_plot_script.py
├── us_plot_01_to_02.py
├── us_plot_03_to_06.py
├── us_trade_export_import_8806_monthly.csv
├── US_cleaned_export_by_hs10.csv
├── US_cleaned_import_by_hs10.csv
└── plot/
    ├── US_EXPORT_01_*.png
    ├── US_EXPORT_02_*.png
    ├── US_EXPORT_03_*.png
    ├── US_EXPORT_04_*.png
    ├── US_EXPORT_05_*.png
    ├── US_EXPORT_06_*.png
    ├── US_IMPORT_01_*.png
    ├── US_IMPORT_02_*.png
    ├── US_IMPORT_03_*.png
    ├── US_IMPORT_04_*.png
    ├── US_IMPORT_05_*.png
    └── US_IMPORT_06_*.png
```

If you are **not on macOS / iCloud**, or you want a different path, you can safely edit the base path strings in:

- `us_pull_and_run_pipeline.py` → `BASE_DIR = Path("...").expanduser()`
- `us_full_hs10_plot_script.py` → `BASE_DIR = Path("...").expanduser()`
- `us_plot_01_to_02.py` → `DATA_DIR = Path("...").expanduser()`
- `us_plot_03_to_06.py` → `DATA_DIR = Path("...").expanduser()`

Just ensure all four scripts point to the **same directory**.

---

## Dependencies

### Python

- Python **3.9+** (tested with 3.11)

### Packages (via `pip`)

From a virtual environment or your base environment:

```bash
python -m pip install pandas requests matplotlib numpy
```

The scripts also use standard‑library modules:
- `pathlib`
- `subprocess`
- `sys`
- `time`
- `calendar`
- `re`

No additional non‑standard dependencies are required.

---

## U.S. Census API Key

The downloader calls the **U.S. Census International Trade Timeseries HS API** and requires an API key.

1. Obtain a key from the U.S. Census Bureau (International Trade API registration page).
2. Open `us_pull_and_run_pipeline.py`.
3. Locate the `API_KEY` line near the top of the file and replace the placeholder value with your key, for example:

```python
API_KEY = "YOUR_CENSUS_API_KEY_HERE"
```

(In future, you can switch this to read from an environment variable if desired.)

---

## How to Run the Full Pipeline

### 1. Place the scripts

Put all four scripts in your chosen base directory (or keep them where they are, as long as the paths inside the files are consistent).

### 2. Configure your base path (if needed)

If you are **not** using the default macOS iCloud path, update the `BASE_DIR` / `DATA_DIR` values as described above.

### 3. Set your Census API key

Edit `us_pull_and_run_pipeline.py` and set `API_KEY`.

### 4. Run the end‑to‑end pipeline

From the directory where `us_pull_and_run_pipeline.py` lives:

```bash
python us_pull_and_run_pipeline.py
```

The script will:

1. Fetch monthly U.S. export/import data for HS6 codes under **8806** (drones) for years 2022–2025.
2. Write `us_trade_export_import_8806_monthly.csv`.
3. Call `us_full_hs10_plot_script.py`, which:
   - Attaches classification metadata (`US_Group`, `NATO_Class`, `MTOW`).
   - Creates quarter/period variables.
   - Saves `US_cleaned_export_by_hs10.csv` and `US_cleaned_import_by_hs10.csv`.
4. Automatically run:
   - `us_plot_01_to_02.py` for EXPORT and IMPORT
   - `us_plot_03_to_06.py` for EXPORT and IMPORT
5. Save all PNG plots under `plot/`.

If everything succeeds, you should see a final message like:

> 🎉 All U.S. plots generated successfully.

---

## Running Individual Steps (Optional)

If you want to re‑run just part of the pipeline:

### Only re‑run the HS6 → HS10 cleaning + all plots

Assuming `us_trade_export_import_8806_monthly.csv` already exists:

```bash
python us_full_hs10_plot_script.py
```

This will overwrite:

- `US_cleaned_export_by_hs10.csv`
- `US_cleaned_import_by_hs10.csv`

and regenerate all plots for both EXPORT and IMPORT.

### Re‑run only the plots

Assuming `US_cleaned_export_by_hs10.csv` and `US_cleaned_import_by_hs10.csv` already exist:

```bash
# EXPORT plots only
python us_plot_01_to_02.py EXPORT
python us_plot_03_to_06.py EXPORT

# IMPORT plots only
python us_plot_01_to_02.py IMPORT
python us_plot_03_to_06.py IMPORT
```

This is useful when you tweak labeling, color palettes, or axis formats.

---

## Notes & Assumptions

- **HS coverage**: The scripts are hard‑coded to HS6 codes under **8806** (unmanned aircraft). If you want to extend to other HS codes, you’ll need to modify the `HS6_LIST` and HS10 mapping dictionary in `us_full_hs10_plot_script.py`.
- **Country aggregations**: Region aggregates such as “EUROPEAN UNION”, “APEC”, etc., are **dropped** so that plots focus on individual countries.
- **Re‑export flag**: `is_reexport` is currently set to `False` for all U.S. flows (because that breakdown is not available in this API endpoint). It is included for consistency with the Japan pipeline.
- **Value and quantity fields**: The pipeline assumes:
  - `CON_VAL_MO` = monthly customs value (USD)
  - `QTY_1_MO` = main physical quantity
  - `QTY_2_MO` may be present but is not emphasized in the plotting.

---

## Troubleshooting

- **No data fetched / API errors**  
  Check:
  - Your API key is valid and active.
  - There are no network issues.
  - The Census API did not change parameter names or HS structure (if it did, adjust `fetch_month` accordingly).

- **Path not found**  
  If you see errors about missing CSVs or directories, confirm that:
  - All `BASE_DIR` / `DATA_DIR` paths inside the scripts point to an existing folder.
  - You have write permission to that folder.

- **Plots look empty / missing countries**  
  The plotting scripts automatically **filter out very small countries** for labeling purposes. The data are still present in the CSVs; only the smallest contributors may be hidden in certain plots to keep figures readable.

---

## License / Attribution

These scripts are intended for internal analytical use on U.S. drone trade flows (HS 8806) and mirror the structure of the existing Japan pipeline.  
If you adapt or publish figures based on this pipeline, please document any modifications you make to the scripts or HS mappings.


"""Deposit input of the H1a appendix (Appendix F, Tables 27 and 29): state economic covariates by quarter.

    THESIS_WORK=~/thesis-data THESIS_DATA=<deposit folder> python3 data/prepare/h1a.py

Reads the two public series the authors compiled (unemployment rate of the Bundesagentur für Arbeit, quarterly mean of
the monthly rates; real GDP growth against the same quarter a year earlier from the quarterly regional estimates of
Lehmann and Wikman, 2025) and writes one table, THESIS_DATA/h1a/covariates.csv: state, year, quarter, unemployment,
gdp_growth. The sixteen states only, 2007 to 2020.
"""
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA

WORK = Path(os.environ.get("THESIS_WORK", "~/thesis-data")).expanduser()
COV = WORK / "h1a_s34_2026-12-07/fullrun/h1a_main_test/cov"

unemployment = pd.read_csv(COV / "unemployment_all_states_quarterly.csv")
gdp = pd.read_csv(COV / "gdp_ifo_all_states_quarterly.csv")
table = unemployment[["state", "year", "quarter", "unemployment_rate_mean"]].merge(
    gdp[["state", "year", "quarter", "gdp_real_growth_yoy_pct"]], on=["state", "year", "quarter"], how="outer")
table = table.rename(columns={"unemployment_rate_mean": "unemployment", "gdp_real_growth_yoy_pct": "gdp_growth"})
table = table[(table.state != "Deutschland") & table.year.between(2007, 2020)].sort_values(["state", "year", "quarter"])
assert table.state.nunique() == 16, sorted(table.state.unique())
path = DATA / "h1a" / "covariates.csv"
path.parent.mkdir(parents=True, exist_ok=True)
table.to_csv(path, index=False)
print(f"{path}: {len(table)} rows, {path.stat().st_size / 1e3:.0f} kB")

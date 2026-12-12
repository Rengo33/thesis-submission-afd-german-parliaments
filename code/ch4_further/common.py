"""Shared by the scripts of Section 4.4 (heterogeneity) and Appendix H.3 (East and West over the years)."""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from config import DB, EAST, OUT

FIVE = ["CDU", "SPD", "GRUENE", "LINKE", "FDP"]
EAST_BERLIN = EAST | {"Berlin"}          # Section 4.4: the five eastern states and Berlin


def connect():
    return sqlite3.connect(DB)


def t_interval(values):
    """Mean, half width of the 95 percent t interval and number of values."""
    values = pd.Series(values, dtype=float).dropna()
    n = len(values)
    half = stats.t.ppf(0.975, n - 1) * values.std() / np.sqrt(n) if n > 1 else np.nan
    return values.mean(), half, n


def write_table(name, text):
    print(text)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    (OUT / "tables" / f"{name}.txt").write_text(text + "\n")

"""Shared by the federal-parliament appendix scripts: paths, the scored federal tables, the output folders."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import style as ps  # noqa: E402,F401
from config import DATA, DB, OUT  # noqa: E402,F401

TABLES = OUT / "tables"
FIGURES = OUT / "figures"


def save(text, name):
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / name).write_text(text + "\n")
    print(text)


def federal_speeches(columns=None):
    return pd.read_csv(DATA / "federal/speech.csv.gz", usecols=columns, low_memory=False)

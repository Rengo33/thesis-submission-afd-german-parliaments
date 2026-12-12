"""Shared by the Section 3.2 scripts: the scored speech tables of the deposit and the output folder."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA, OUT  # noqa: E402

TABLES = OUT / "tables"
NAME = {"CDU": "CDU/CSU", "SPD": "SPD", "GRUENE": "Greens", "LINKE": "Die Linke", "FDP": "FDP", "AfD": "AfD",
        "FW": "Freie Wähler", "BSW": "BSW"}


def true(column):
    """Boolean flag stored as True/False or 1/0."""
    return column.astype(str).str.lower().isin(["true", "1", "1.0"])


def state_speeches(columns):
    """The scored state table; analysis_ok marks the analysis sample (members of parliament, 100+ words)."""
    d = pd.read_csv(DATA / "state/speech.csv.gz", usecols=columns, low_memory=False)
    for c in ("analysis_ok", "analysis_ok_incl_gov", "scored", "robust_short_50_99"):
        if c in d:
            d[c] = true(d[c])
    return d


def save(text, name):
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / name).write_text(text + "\n")
    print(text)

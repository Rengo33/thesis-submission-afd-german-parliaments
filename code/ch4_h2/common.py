"""Shared by the H2 scripts (Section 4.2.3, Appendices F.4 and H.2): positions of the established parties in the year before and
the year after the AfD's entry, within each state parliament.

Speeches up to March 2020 (the corpus that covers every entry), quarters -4 to -1 against 1 to 4, entry quarter left out.
A party counts in a parliament if it has at least five speeches with a clear position in both years; the Freie Wähler
are left out (they meet this rule in Bavaria only).
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DB

FIVE = ["CDU", "SPD", "GRUENE", "LINKE", "FDP"]
SCALES = {"lr": "lr_ok", "imm": "imm_pos_ok"}     # position and its "clear position" flag
MIN_PLACED = 5


def entry_year_speeches():
    """State parliament speeches of the year before and the year after entry, with `after` = True for the year after."""
    con = sqlite3.connect(DB)
    speeches = pd.read_sql("SELECT state, party, event_quarter, topic, lr, lr_ok, imm, imm_pos_ok FROM speech "
                           "WHERE chamber = 'landtag' AND date < '2020-04-01' AND event_quarter BETWEEN -4 AND 4 AND event_quarter <> 0", con)
    speeches["after"] = speeches.event_quarter > 0
    return speeches


def party_positions(speeches, scale, parties=FIVE):
    """Mean position per parliament and party before (column False) and after (column True), parties meeting the rule."""
    placed = speeches[(speeches[SCALES[scale]] == 1) & speeches.party.isin(parties)]
    cells = placed.groupby(["state", "party", "after"])[scale].agg(["mean", "size"])
    return cells[cells["size"] >= MIN_PLACED]["mean"].unstack().dropna()


def distance(positions):
    """Average distance of each party from the mean position of the other parties in the same parliament."""
    return np.mean([abs(positions[p] - positions.drop(p).mean()) for p in positions.index])


def pooled_changes(positions):
    """Per parliament with at least two parties: change in the common movement (mean over the parties of their change)
    and in the distance between the parties, year after minus year before."""
    rows = {}
    for state, cells in positions.groupby(level="state"):
        cells = cells.droplevel("state")
        if len(cells) >= 2:
            rows[state] = {"common": (cells[True] - cells[False]).mean(), "distance": distance(cells[True]) - distance(cells[False])}
    return pd.DataFrame(rows).T


def t_interval(values):
    """Mean, 95 percent t interval and number of values."""
    values = pd.Series(values, dtype=float).dropna()
    n = len(values)
    half = stats.t.ppf(0.975, n - 1) * values.std() / n ** 0.5
    return values.mean(), values.mean() - half, values.mean() + half, n

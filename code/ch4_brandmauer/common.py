"""Shared by the scripts of Section 4.3 (the Brandmauer over time, 2009-2026)."""
import sqlite3
import sys
from pathlib import Path

import matplotlib.transforms as transforms
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from config import DB, OUT

FIVE = ["CDU", "SPD", "GRUENE", "LINKE", "FDP"]
ENTRY_FEDERAL = 2017.8                     # first sitting of the 19th federal parliament, 24 October 2017
# Federal governments from the day the cabinet took office; the last entry closes the bar.
FEDERAL_COALITIONS = [(2005 + 326 / 365, ["CDU", "SPD"]), (2009 + 300 / 365, ["CDU", "FDP"]), (2013 + 350 / 365, ["CDU", "SPD"]),
                      (2021 + 341 / 365, ["SPD", "GRUENE", "FDP"]), (2025 + 125 / 365, ["CDU", "SPD"]), (2027.5, None)]


def connect():
    return sqlite3.connect(DB)


def within(by_state):
    """Rows parliaments, columns years: mean over parliaments and the half width of a 95 percent t interval of the
    deviations of each parliament from its own mean over the years shown (level differences between parliaments
    say nothing about the change over time)."""
    by_state = by_state.astype(float)
    deviations = by_state.sub(by_state.mean(axis=1), axis=0)
    n = deviations.notna().sum()
    half = stats.t.ppf(0.975, (n - 1).clip(lower=1)) * deviations.std() / np.sqrt(n)
    return by_state.mean(), half


def binomial_half(share, n):
    """Half width of a normal 95 percent interval of a share (in percent)."""
    return 196 * np.sqrt(share * (1 - share) / n)


def shade_state(ax, top, pandemic=True):
    """Years of the first entries into the state parliaments and the pandemic."""
    ax.axvspan(2014, 2018.9, color=ps.SHADE, lw=0, zorder=0)
    ax.text(2014.1, top, "AfD enters", fontsize=8, color="0.4", va="top")
    if pandemic:
        ax.axvspan(2020.25, 2022, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
        ax.text(2020.35, top, "Pandemic", fontsize=8, color="0.4", va="top")


def year_ticks(ax):
    ax.set_xticks(range(2010, 2027, 4))


def coalition_bar(ax, y0=1.02, height=0.07):
    """A bar above the panel, one stripe per party of the federal government in its colour."""
    blend = transforms.blended_transform_factory(ax.transData, ax.transAxes)
    low, high = ax.get_xlim()
    for (start, parties), (end, _) in zip(FEDERAL_COALITIONS, FEDERAL_COALITIONS[1:]):
        start, end = max(start, low), min(end, high)
        if end <= start:
            continue
        for j, party in enumerate(parties):
            ax.add_patch(ps.plt.Rectangle((start, y0 + height * j / len(parties)), end - start, height / len(parties),
                                          transform=blend, color=ps.PARTY[party], lw=0, clip_on=False))
    for loc in ("left", "center"):
        if ax.get_title(loc=loc):
            ax.set_title(ax.get_title(loc=loc), loc=loc, pad=20)


def write_table(name, text):
    print(text)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    (OUT / "tables" / f"{name}.txt").write_text(text + "\n")

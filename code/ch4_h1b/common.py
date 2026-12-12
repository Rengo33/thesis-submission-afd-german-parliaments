"""Shared by the H1b figures (Section 4.2.2 and its continuation in Sections 4.3.2 and Appendix H.1).

Mentions: one row per speech and party it names (pair table of the analysis database), the speaker from an established
party, the named party another party.
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DB, ESTABLISHED, FORMS, OUT  # noqa: E402

FIGURES = OUT / "figures"
TABLES = OUT / "tables"
MIN_MENTIONS = 20        # a parliament enters a mean only with at least 20 mentions in the group


def mentions(chamber="landtag", extra=""):
    """Mentions by an established party of another party, with the parliament and the quarter since entry."""
    con = sqlite3.connect(DB)
    p = pd.read_sql("SELECT sid, chamber, party, in_gov g, target, target_in_gov tg, afd_seated seat, event_quarter eqt, "
                    f"corpus, crit, hostile, personal{extra} FROM pair WHERE chamber = ?", con, params=(chamber,))
    p = p.merge(pd.read_sql("SELECT sid, state FROM speech", con), on="sid")
    return p[p.party.isin(ESTABLISHED) & (p.party != p.target)]


def first_year(p):
    """The four quarters after the AfD's first sitting (state parliaments, corpus to March 2020)."""
    return p[p.eqt.between(1, 4) & (p.corpus == "v5_3")]


def benchmarks(p):
    """The AfD against three comparison groups: (label, mentions of the comparison group, mentions of the AfD)."""
    afd = p[p.target == "AfD"]
    est = p[p.target.isin(ESTABLISHED)]
    return [
        ("Other opposition parties", est[est.tg == 0], afd),
        ("CDU/CSU or SPD in opposition", est[(est.tg == 0) & est.target.isin(["CDU", "SPD"])], afd),
        ("Governing parties, named\nby the opposition", est[(est.tg == 1) & (est.g == 0)], afd[afd.g == 0]),
    ]


def by_parliament(d, y):
    """Share of mentions with y, in percent, per parliament with at least MIN_MENTIONS mentions."""
    g = d.groupby("state")[y].agg(["mean", "size"])
    return g[g["size"] >= MIN_MENTIONS]["mean"] * 100


def tci(v):
    """Mean, half width of the 95 percent t interval, and n."""
    v = pd.Series(v, dtype=float).dropna()
    n = len(v)
    half = stats.t.ppf(0.975, n - 1) * v.std() / np.sqrt(n) if n > 1 else np.nan
    return v.mean(), half, n


def paired_gap(comparison, afd, y):
    """AfD minus comparison group over parliaments with enough mentions of both: group means, mean gap, half width, n."""
    a, b = by_parliament(afd, y), by_parliament(comparison, y)
    ix = a.index.intersection(b.index)
    m, h, n = tci(a[ix] - b[ix])
    return b[ix].mean(), a[ix].mean(), m, h, n


def signed(v, fmt="+.0f"):
    return format(v, fmt).replace("-", "−")

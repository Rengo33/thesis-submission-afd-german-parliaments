"""Applause and interjections between parties: the frame that every reaction figure and table reads.

One row per analysed speech (established parties and the AfD) and per party seated in that parliament and quarter, with
the applause and interjections of that party during the speech (data/prepare/reactions.py) and the speaker's words.
A rate is reactions per 10,000 words of the speaker and per reacting party.
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, DB, ESTABLISHED, OUT, SPEC  # noqa: E402

FIVE = ["CDU", "SPD", "GRUENE", "LINKE", "FDP"]
FIGURES = OUT / "figures"
TABLES = OUT / "tables"


def reactions():
    """Speech x seated reacting party, with columns app, int (counts), w (words), sg (reacting party governs) and rel."""
    speech = pd.read_sql("SELECT speech_id, chamber, state, date, year, quarter, event_quarter eqt, afd_seated, party, "
                         "in_gov, word_count w, names_afd FROM speech", sqlite3.connect(DB))
    speech = speech[speech.party.isin(ESTABLISHED + ["AfD"])].copy()
    speech["q"] = speech.year * 4 + speech.quarter - 1
    by_party = speech.groupby(["state", "q", "party"]).in_gov.agg(["mean", "size"]).query("size >= 5").reset_index()
    seated = by_party.groupby(["state", "q"]).party.agg(sorted).to_dict()
    governing = by_party[by_party["mean"] > 0.5].groupby(["state", "q"]).party.agg(set).to_dict()

    counts = pd.read_csv(DATA / "reactions" / "reactions.csv.gz").rename(
        columns={"reacting_party": "source", "applause": "app", "interjections": "int"})
    x = speech.assign(source=[seated.get(k, []) for k in zip(speech.state, speech.q)]).explode("source")
    x = x.dropna(subset=["source"]).merge(counts, on=["speech_id", "source"], how="left").fillna({"app": 0, "int": 0})
    x["sg"] = [s in governing.get(k, ()) for s, k in zip(x.source, zip(x.state, x.q))]
    speaker_gov = x.in_gov == 1
    x["rel"] = np.select(
        [x.source == x.party, x.party == "AfD", x.source == "AfD", x.sg & speaker_gov, x.sg != speaker_gov],
        ["own", "to AfD", "from AfD", "partner", "across"], "opp-opp")
    return x


def rate(d, by, y, min_words=20000):
    """Reactions y per 10,000 words, per parliament (and `by`), in cells with at least `min_words` words."""
    z = d.groupby(["state"] + by)[[y, "w"]].sum()
    z = z[z.w >= min_words]
    return 1e4 * z[y] / z.w


def first_sitting_quarters(x):
    """Quarter of the AfD's first sitting in each state parliament (quarter index year*4 + quarter - 1)."""
    s = x[(x.chamber == "landtag") & x.eqt.notna()].drop_duplicates("speech_id")
    return (s.q - s.eqt).groupby(s.state).agg(lambda v: int(v.mode()[0])).to_dict()


def ordinary_elections(entry):
    """Quarter of the first sitting after each election before the AfD's entry (election + 30 days if not recorded)."""
    states = json.loads((SPEC / "state_timeline_2008_2019.json").read_text())["states"]
    out = []
    for s in states:
        for term in s["terms"]:
            first = pd.Timestamp(term["first_sitting"]) if term["first_sitting"] else pd.Timestamp(term["election"]) + pd.Timedelta(days=30)
            q = 4 * first.year + first.quarter - 1
            if q < entry[s["state"]]:
                out.append((s["state"], q))
    return out

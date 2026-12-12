"""Data and estimators of the H1a comparison (Section 4.2.1), shared by the scripts of this folder and of appendix_did/.

Speakers and targets: the established parties (config.ESTABLISHED). Outcome: of the speeches by an established party
that name another established party, the share that criticise one (one of the six forms at or above CUT_CRITICISM).
State parliaments to March 2020, members of parliament, the year before entry (quarters -4 to -1) against the year
after (1 to 4); the quarter of entry is left out. A year is the mean of its quarter cells with at least 30 naming
speeches, and needs at least three such quarters. Entry = the quarter of the first sitting with the AfD.
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import CUT_CRITICISM, DATA, DB, ESTABLISHED, FORMS, FOUR, OUT, SPEC

MIN_CELL = 30          # naming speeches in a quarter cell
MIN_QUARTERS = 3       # quarter cells needed for a year
BEFORE = (-4, -1)
AFTER = (1, 4)

NAME = {"Baden-Württemberg": "Baden-Württemberg", "Bayern": "Bavaria", "Berlin": "Berlin", "Brandenburg": "Brandenburg",
        "Bremen": "Bremen", "Hamburg": "Hamburg", "Hessen": "Hesse", "Mecklenburg-Vorpommern": "Mecklenburg-W. Pomerania",
        "Niedersachsen": "Lower Saxony", "Nordrhein-Westfalen": "North Rhine-Westphalia", "Rheinland-Pfalz": "Rhineland-Palatinate",
        "Saarland": "Saarland", "Sachsen": "Saxony", "Sachsen-Anhalt": "Saxony-Anhalt", "Schleswig-Holstein": "Schleswig-Holstein",
        "Thüringen": "Thuringia"}


def load():
    """Speeches to March 2020 (members of parliament and government members), with the established parties each names
    and criticises, and the government flag of the analysis database."""
    speech = pd.read_csv(DATA / "state/speech.csv.gz", low_memory=False,
                         usecols=["speech_id", "speaker", "state", "party", "date", "event_quarter", "role", "analysis_ok",
                                  "analysis_ok_incl_gov", "scored"])
    speech = speech[speech.scored & speech.analysis_ok_incl_gov & (speech.date < "2020-04-01")].copy()
    day = pd.to_datetime(speech.date)
    speech["q"] = 4 * day.dt.year + day.dt.quarter - 1
    pair = pd.read_csv(DATA / "state/pair.csv.gz", usecols=["speech_id", "party", "target"] + FORMS)
    pair = pair[pair.speech_id.isin(speech.speech_id) & (pair.party != pair.target) & (pair.target != "AfD")]
    pair["crit"] = (pair[FORMS] >= CUT_CRITICISM).any(axis=1)
    named = pair.groupby("speech_id").target.agg(frozenset)
    criticised = pair[pair.crit].groupby("speech_id").target.agg(frozenset)
    speech["named"] = [named.get(i, frozenset()) for i in speech.speech_id]
    speech["critd"] = [criticised.get(i, frozenset()) for i in speech.speech_id]
    con = sqlite3.connect(DB)
    gov = pd.read_sql("SELECT speech_id, in_gov FROM speech WHERE chamber = 'landtag'", con).set_index("speech_id").in_gov
    speech["gov"] = speech.speech_id.map(gov)
    return speech


S = load()
G = (S.q - S.event_quarter).groupby(S.state).agg(lambda v: int(v.mode()[0])).to_dict()     # entry quarter per parliament
STATES = sorted(G)
ALL = {s: x for s, x in S.groupby("state")}                                  # with government members
MP = {s: x for s, x in S[S.analysis_ok].groupby("state")}                    # members of parliament only
TIMELINE = {s["state"]: s for s in json.loads((SPEC / "state_timeline_2008_2019.json").read_text())["states"]}


def term_quarter(term, sitting=True):
    """Quarter in which a new parliament first sits (election day plus 30 days where the first sitting is not recorded),
    or with sitting=False the quarter of election day."""
    if sitting and term["first_sitting"]:
        day = pd.Timestamp(term["first_sitting"])
    elif sitting:
        day = pd.Timestamp(term["election"]) + pd.Timedelta(days=30)
    else:
        day = pd.Timestamp(term["election"])
    return 4 * day.year + day.quarter - 1


# Ordinary elections: the sixteen from September 2009 at which the AfD did not enter (2009 to 2013, before it won seats).
ORDINARY = [(s, t) for s in STATES for t in TIMELINE[s]["terms"] if t["election"] >= "2009-09" and term_quarter(t) < G[s]]


def flags(x, parties):
    """Speeches by `parties`, flagged: names another of them / criticises another of them."""
    parties = frozenset(parties)
    x = x[x.party.isin(parties)]
    return x.assign(name=[bool(t & parties) for t in x.named], crit=[bool(t & parties) for t in x.critd])


def seated(s, e, src=MP):
    """Established parties with 20 or more speeches in the year before and in the year after quarter e."""
    x = src[s]
    before = x[(x.q - e).between(*BEFORE)].party.value_counts()
    after = x[(x.q - e).between(*AFTER)].party.value_counts()
    return [p for p in ESTABLISHED if before.get(p, 0) >= 20 and after.get(p, 0) >= 20]


def rate(x, y="cond"):
    """cond: share of the naming speeches that criticise; name: share of speeches that name; crit: share that criticise."""
    if y == "cond":
        return 100 * x.crit.sum() / x.name.sum()
    return 100 * x[y].mean()


def year(x, e, window, y="cond"):
    """Level of one window (quarters since e): mean of the quarter cells with enough speeches."""
    x = x[(x.q - e).between(*window)]
    cells = []
    for _, z in x.groupby("q"):
        n = z.name.sum() if y == "cond" else len(z)
        if n >= MIN_CELL:
            cells.append(rate(z, y))
    return np.mean(cells) if len(cells) >= min(MIN_QUARTERS, window[1] - window[0] + 1) else np.nan


def change(s, e, parties=ESTABLISHED, y="cond", src=MP, before=BEFORE, after=AFTER):
    """Year after minus year before in parliament s around quarter e; parties="seated" for the parties seated in both."""
    if parties == "seated":
        parties = seated(s, e, src)
    x = flags(src[s], parties)
    return year(x, e, after, y) - year(x, e, before, y)


def at_entry(**kw):
    return pd.Series({s: change(s, G[s], **kw) for s in STATES})


def at_ordinary(**kw):
    return pd.Series({(s, t["election"]): change(s, term_quarter(t), **kw) for s, t in ORDINARY})


def mean_ci(x):
    """Mean with the t interval over parliaments, p, and how many fall: (mean, low, high, p, falls, n)."""
    x = pd.Series(x, dtype=float).dropna()
    half = stats.t.ppf(.975, len(x) - 1) * x.sem()
    return x.mean(), x.mean() - half, x.mean() + half, stats.ttest_1samp(x, 0).pvalue, int((x < 0).sum()), len(x)


def welch(a, b):
    """Difference of two means with the Welch interval: (difference, low, high, p)."""
    a = pd.Series(a, dtype=float).dropna()
    b = pd.Series(b, dtype=float).dropna()
    test = stats.ttest_ind(a, b, equal_var=False)
    interval = test.confidence_interval()
    return a.mean() - b.mean(), interval.low, interval.high, test.pvalue


def fmt(r, digits=1):
    """One result of mean_ci or welch as text."""
    head = f"{r[0]:+6.{digits}f} [{r[1]:+.{digits}f}, {r[2]:+.{digits}f}] p {r[3]:.3f}"
    return head + (f" falls {r[4]}/{r[5]}" if len(r) == 6 else "")


def did(states, before, after, gap=None, y="cond", parties=ESTABLISHED):
    """Per entered parliament: its change minus the mean change, over the same quarters, of the parliaments not yet
    entered `gap` quarters after its entry (default: by the end of the window after)."""
    out = {}
    for s in states:
        lag = after[1] if gap is None else gap
        controls = [change(c, G[s], parties, y, MP, before, after) for c in states if c != s and G[c] > G[s] + lag]
        controls = [v for v in controls if not np.isnan(v)]
        own = change(s, G[s], parties, y, MP, before, after)
        if controls and not np.isnan(own):
            out[s] = own - np.mean(controls)
    return pd.Series(out, dtype=float)


def jackknife(before, after, gap=None, **kw):
    """Mean of `did` over parliaments with a delete-one-parliament jackknife SE; t with parliaments - 1 df.
    Returns (estimate, SE, low, high, p, parliaments, falls)."""
    full = did(STATES, before, after, gap, **kw)
    n = len(STATES)
    reps = np.array([did([c for c in STATES if c != s], before, after, gap, **kw).mean() for s in STATES])
    se = np.sqrt((n - 1) / n * ((reps - reps.mean()) ** 2).sum())
    half = stats.t.ppf(.975, len(full) - 1) * se
    p = 2 * stats.t.sf(abs(full.mean() / se), len(full) - 1)
    return full.mean(), se, full.mean() - half, full.mean() + half, p, len(full), int((full < 0).sum())

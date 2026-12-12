"""Appendix F.3 (app:h1a-short), the two further H1a checks; also the coalition share cited in Section 4.2.1.

1. Coalition partners. Pairs of a speech and a named established party (members of parliament, the year before against
   the year after entry, sixteen parliaments), classed by the relation of speaker and target in the government of the
   day (analysis database): coalition partners, government towards opposition, opposition towards government, between
   opposition parties. Per parliament: the share of pairs that criticise, as observed and with the after-entry rates
   weighted by the before-entry mix of relations. Mean over parliaments, t interval.
2. Short speeches. The random sample of speeches of 50 to 99 words that was scored (column robust_short_50_99) is added
   to the main comparison of ch4_h1a/common.py, each weighted by the size of the pool it was drawn from over the size of
   the sample; the quarter cells stay those of the speeches of 100 words or more.

Writes out/tables/h1a_further_checks.txt.
"""
import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

import common as m
from common import ESTABLISHED, G, STATES, h1a

RELATIONS = ["partner", "gov>opp", "opp>gov", "opp>opp"]
SHORT_POOL = 25104       # speeches of 50 to 99 words that pass every other rule, March 2020 and before (build log)
lines = []


def out(text=""):
    print(text)
    lines.append(text)


def ci(x):
    x = pd.Series(x, dtype=float).dropna()
    half = stats.t.ppf(.975, len(x) - 1) * x.sem()
    return f"{x.mean():+5.1f} [{x.mean() - half:+.1f}, {x.mean() + half:+.1f}] ({len(x)} parliaments, {(x < 0).sum()} fall)"


pairs = pd.read_sql("SELECT state, date, event_quarter, party, in_gov, target, target_in_gov, crit FROM pair "
                    "WHERE chamber = 'landtag' AND date < '2020-04-01'", sqlite3.connect(h1a.DB))
pairs = pairs[pairs.party.isin(ESTABLISHED) & pairs.target.isin(ESTABLISHED)]
pairs["relation"] = np.select([pairs.in_gov.eq(1) & pairs.target_in_gov.eq(1), pairs.in_gov.eq(1), pairs.target_in_gov.eq(1)],
                              RELATIONS[:3], RELATIONS[3])
rows = []
for s in STATES:
    x = pairs[pairs.state == s]
    before = x[x.event_quarter.between(*h1a.BEFORE)]
    after = x[x.event_quarter.between(*h1a.AFTER)]
    mix = before.relation.value_counts(normalize=True).reindex(RELATIONS, fill_value=0)
    rate_before = before.groupby("relation").crit.mean().reindex(RELATIONS)
    rate_after = after.groupby("relation").crit.mean().reindex(RELATIONS)
    held = (mix * rate_after.fillna(rate_before)).sum() / mix[rate_after.notna() | rate_before.notna()].sum()
    rows.append({"state": s, "before": 100 * before.crit.mean(), "after": 100 * after.crit.mean(), "held": 100 * held,
                 "partners_before": 100 * mix["partner"],
                 "partners_after": 100 * after.relation.value_counts(normalize=True).get("partner", 0)})
D = pd.DataFrame(rows)
out("1. Pairs of a speech and a named established party: share criticised, year after minus year before (pp)")
out(f"   share of coalition partners among the named parties: {D.partners_before.mean():.1f} -> {D.partners_after.mean():.1f} %")
out(f"   observed change                       {ci(D.after - D.before)}")
out(f"   mix of relations held at its level    {ci(D.held - D.before)}")
out()

speech = pd.read_csv(h1a.DATA / "state/speech.csv.gz", low_memory=False,
                     usecols=["speech_id", "state", "party", "date", "role", "analysis_ok", "scored", "robust_short_50_99"])
speech = speech[speech.scored & (speech.date < "2020-04-01")]
weight = SHORT_POOL / speech.robust_short_50_99.sum()         # the whole sample, all parties and roles
speech = speech[speech.analysis_ok | (speech.robust_short_50_99 & speech.role.eq("mp"))]
speech = speech[speech.party.isin(ESTABLISHED)].copy()
day = pd.to_datetime(speech.date)
speech["q"] = 4 * day.dt.year + day.dt.quarter - 1
named = pd.read_csv(h1a.DATA / "state/pair.csv.gz", usecols=["speech_id", "party", "target"] + h1a.FORMS)
named = named[named.speech_id.isin(speech.speech_id) & (named.party != named.target) & named.target.isin(ESTABLISHED)]
speech["name"] = speech.speech_id.isin(named.speech_id)
speech["crit"] = speech.speech_id.isin(named.speech_id[(named[h1a.FORMS] >= h1a.CUT_CRITICISM).any(axis=1)])
speech["short"] = speech.robust_short_50_99
speech["w"] = np.where(speech.short, weight, 1.0)


def year(x, e, window, with_short):
    cells = []
    for _, z in x[(x.q - e).between(*window)].groupby("q"):
        if z[~z.short].name.sum() < h1a.MIN_CELL:
            continue
        z = z if with_short else z[~z.short]
        cells.append(100 * (z.w * z.crit).sum() / (z.w * z.name).sum())
    return np.mean(cells) if len(cells) >= h1a.MIN_QUARTERS else np.nan


out(f"2. Short speeches: {SHORT_POOL / weight:,.0f} of {SHORT_POOL:,} speeches of 50 to 99 words scored, weight {weight:.2f}")
by_state = {s: x for s, x in speech.groupby("state")}
for label, with_short in (("100 words or more (main)", False), ("with the speeches of 50 to 99 words", True)):
    change = [year(by_state[s], G[s], h1a.AFTER, with_short) - year(by_state[s], G[s], h1a.BEFORE, with_short) for s in STATES]
    out(f"   {label:38s} {ci(change)}")
m.write("h1a_further_checks.txt", lines)

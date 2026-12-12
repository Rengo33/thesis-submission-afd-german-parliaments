"""Table 22 (tab:bt-all, Appendix B.9), summarised in Section 4.3.

Speeches of the federal scoring run v6_10_nov (22 Oct 2013 to 2019) by the established parties seated in the federal
parliament: CDU/CSU, SPD, Greens, Die Linke and the FDP, the FDP counted as a named party in every year. Main measure:
of the speeches naming another established party, the share that criticise one (one of the six forms >= 0.5). Before
entry = Q4 2013 to Q3 2017; after = 2018; the entry quarter is left out. 95% intervals: bootstrap over speakers, 2,000
draws, the same draw for both periods.

Panels A to D: the main measure, who changes, robustness, and which parties are criticised.
Panel E: how the AfD, the FDP and the Greens and Die Linke are treated when named in 2018 (hostile tone >= 0.45,
personal criticism >= 0.55); interval of the difference AfD minus FDP.
Panel F: mean left-right and immigration position of the four parties (speeches with a clear position) and their
distance (mean absolute distance of each party from the mean of the other three), year before entry against 2018.
"""
import sqlite3

import numpy as np
import pandas as pd

from common import DB, federal_speeches, save
from config import CUT_CRITICISM, CUT_HOSTILE, CUT_PERSONAL, DATA, FORMS, FOUR

SEED = 20261123
DRAWS = 2000
ESTABLISHED = FOUR + ["FDP"]
PERIODS = {"before": ("2013-10-01", "2017-09-30"), "nocampaign": ("2013-10-01", "2016-09-30"),
           "campaign": ("2016-10-01", "2017-09-30"), "2018": ("2018-01-01", "2018-12-31"), "2018-19": ("2018-01-01", "2019-12-31")}
lines = []


def period(d, name):
    return d[d.date.between(*PERIODS[name])]


def out(text):
    lines.append(text)


# ---- speeches and the parties they name
speeches = federal_speeches(["speech_id", "speaker", "date", "party", "role", "run", "main_sample", "zq_request", "zq_opens", "chair_cut_words"])
speeches = speeches[speeches.run.eq("v6_10_nov") & speeches.party.isin(ESTABLISHED)].copy()
pairs = pd.read_csv(DATA / "federal/pair.csv.gz", usecols=["speech_id", "target", "party", "tone2", "sharp2"] + FORMS)
pairs = pairs[pairs.speech_id.isin(speeches.speech_id) & pairs.party.ne(pairs.target)].copy()
pairs["crit"] = (pairs[FORMS] >= CUT_CRITICISM).any(axis=1)
pairs["host"] = pairs.tone2 >= CUT_HOSTILE
pairs["pers"] = pairs.sharp2 >= CUT_PERSONAL
named_established = pairs.target.isin(ESTABLISHED)
named_four = pairs.target.isin(FOUR) & pairs.party.isin(FOUR)
for column, mask in (("name", named_established), ("crit", named_established & pairs.crit), ("name4", named_four),
                     ("crit4", named_four & pairs.crit), ("afd", pairs.target.eq("AfD") & pairs.crit)):
    speeches[column] = speeches.speech_id.isin(pairs.speech_id[mask])
main = speeches[speeches.main_sample.eq(1)]
rng = np.random.default_rng(SEED)


def bootstrap(a, b, numerator, denominator=None):
    """Share in a and in b (ratio of sums; no denominator = share of speeches), their difference and its 95% interval."""
    ids = pd.Index(sorted(set(a.speaker) | set(b.speaker)))

    def sums(d):
        by_speaker = d.groupby("speaker")
        num = by_speaker[numerator].sum().reindex(ids).fillna(0).values
        den = (by_speaker[denominator].sum() if denominator else by_speaker.size()).reindex(ids).fillna(0).values
        return num, den

    (a1, a0), (b1, b0) = sums(a), sums(b)
    weights = rng.multinomial(len(ids), np.ones(len(ids)) / len(ids), DRAWS)
    share = lambda x1, x0: 100 * (weights @ x1) / np.maximum(weights @ x0, 1)
    va = 100 * a1.sum() / a0.sum()
    vb = 100 * b1.sum() / b0.sum()
    lo, hi = np.percentile(share(b1, b0) - share(a1, a0), [2.5, 97.5])
    return va, vb, vb - va, lo, hi


def row(label, d, before="before", after="2018", four=False):
    """Main measure (criticise | name), with the share naming and the share criticising (all speeches) for reference."""
    s = "4" if four else ""
    a = period(d, before)
    b = period(d, after)
    results = [bootstrap(a, b, "crit" + s, "name" + s), bootstrap(a, b, "name" + s), bootstrap(a, b, "crit" + s)]
    out(f"  {label:58s}" + " | ".join(f"{x[0]:5.1f} {x[1]:5.1f} {x[2]:+5.1f} [{x[3]:+.1f}, {x[4]:+.1f}]" for x in results))


out(f"speeches: {len(main):,}, before {len(period(main, 'before')):,}, 2018 {len(period(main, '2018')):,}, speakers {main.speaker.nunique()}")
out(f"  {'':58s}criticise | name (main)        | name another established party | criticise (all speeches)")
out("A. Speeches naming another established party that criticise one")
row("members of parliament and government members, all quarters before", main)
row("against the quarters before the campaign year", main, "nocampaign")
row("against the campaign year", main, "campaign")
row("2018 and 2019 together", main, after="2018-19")
for party, name in zip(FOUR, ("CDU/CSU", "SPD", "Greens", "Die Linke")):
    row(name, main[main.party.eq(party)])
out("B. Who changes")
row("members of parliament", main[main.role.eq("mp")])
row("government members", main[main.role.eq("government")])
out("  share of government speeches: " + ", ".join(f"{p} {100 * period(main, p).role.eq('government').mean():.1f}%" for p in ("before", "2018")))
out("C. Robustness")
row("four parties only, without the FDP", main[main.party.isin(FOUR)], four=True)
row("one year on each side, members of parliament", main[main.role.eq("mp")], "campaign")
row("without Q1 2018 (caretaker government)", main[~main.date.between("2018-01-01", "2018-03-31")])
mps = main[main.role.eq("mp")]
both = set(period(mps, "before").speaker) & set(period(mps, "2018").speaker)
row(f"only members of parliament who speak in both terms ({len(both)})", mps[mps.speaker.isin(both)])
row("with the speeches of 50-99 words", speeches)
row("without speeches flagged for interposed questions", main[main.zq_request.eq(0) & main.zq_opens.eq(0)])
row("without speeches shortened by the chair-text cut", main[main.chair_cut_words.eq(0)])
out("D. Which parties are criticised (share of all speeches)")
for label, rule in (("only established parties", lambda d: d.crit & ~d.afd), ("only the AfD", lambda d: d.afd & ~d.crit),
                    ("the AfD and an established party", lambda d: d.afd & d.crit), ("any party", lambda d: d.afd | d.crit)):
    out(f"  {label:58s}{100 * rule(period(main, 'before')).mean():5.1f} {100 * rule(period(main, '2018')).mean():5.1f}")

# ---- E: treatment when named, 2018
out("E. Treatment when named, 2018: AfD / FDP / Greens and Die Linke; AfD minus FDP [95% CI]")
in_2018 = period(main, "2018")
named = pairs[pairs.speech_id.isin(in_2018.speech_id)].merge(speeches[["speech_id", "speaker"]], on="speech_id")
groups = {"AfD": named[named.target.eq("AfD")], "FDP": named[named.target.eq("FDP")], "GL": named[named.target.isin(["GRUENE", "LINKE"])]}
ids = pd.Index(sorted(set(named.speaker)))
# Panel E uses the random generator as it stands after the three bootstraps of the row "one year on each side, members
# of parliament" (panel C): a new generator is advanced by those three draws, so that the intervals of panel E are those
# reported in the thesis.
rng = np.random.default_rng(SEED)
one_year_speakers = len(set(period(mps, "campaign").speaker) | set(period(mps, "2018").speaker))
for _ in range(3):
    rng.multinomial(one_year_speakers, np.ones(one_year_speakers) / one_year_speakers, DRAWS)
for outcome, label in (("crit", "criticised"), ("host", "hostile tone"), ("pers", "personal criticism")):
    def sums(d):
        by_speaker = d.groupby("speaker")
        return by_speaker[outcome].sum().reindex(ids).fillna(0).values, by_speaker.size().reindex(ids).fillna(0).values
    (a1, a0), (b1, b0) = sums(groups["AfD"]), sums(groups["FDP"])
    weights = rng.multinomial(len(ids), np.ones(len(ids)) / len(ids), DRAWS)
    lo, hi = np.percentile(100 * ((weights @ a1) / (weights @ a0) - (weights @ b1) / (weights @ b0)), [2.5, 97.5])
    shares = [100 * g[outcome].mean() for g in groups.values()]
    out(f"  {label:58s}{shares[0]:5.1f} / {shares[1]:5.1f} / {shares[2]:5.1f}   {shares[0] - shares[1]:+5.1f} [{lo:+.1f}, {hi:+.1f}]")
naming_afd = 100 * in_2018.speech_id.isin(groups["AfD"].speech_id).mean()
naming_fdp = 100 * in_2018[in_2018.party.ne("FDP")].speech_id.isin(groups["FDP"].speech_id).mean()
out(f"  {'share of speeches naming the party':58s}{naming_afd:5.1f} / {naming_fdp:5.1f}")

# ---- F: positions of the four parties, members of parliament (analysis database)
out("F. Positions of CDU/CSU, SPD, Greens and Die Linke (0-4 scale), Q4 2016 to Q3 2017 against 2018")
positions = pd.read_sql("SELECT speaker, date, party, lr, lr_ok, imm, imm_pos_ok FROM speech WHERE chamber = 'bundestag'", sqlite3.connect(DB))
positions = positions[positions.party.isin(FOUR)]
rng = np.random.default_rng(SEED)


def mean_and_distance(d, scale):
    by_party = d.groupby("party")[scale].mean().reindex(FOUR)
    return by_party.mean(), np.mean([abs(by_party[p] - by_party.drop(p).mean()) for p in FOUR])


for scale, clear, label in (("lr", "lr_ok", "left-right"), ("imm", "imm_pos_ok", "immigration")):
    a = period(positions, "campaign")
    b = period(positions, "2018")
    a = a[a[clear].eq(1)]
    b = b[b[clear].eq(1)]
    va = mean_and_distance(a, scale)
    vb = mean_and_distance(b, scale)
    ids = np.array(sorted(set(a.speaker) | set(b.speaker)))
    by_a = dict(tuple(a.groupby("speaker")))
    by_b = dict(tuple(b.groupby("speaker")))
    differences = []
    for _ in range(DRAWS):
        draw = rng.choice(ids, len(ids))
        x = pd.concat([by_a[i] for i in draw if i in by_a])
        y = pd.concat([by_b[i] for i in draw if i in by_b])
        differences.append(np.subtract(mean_and_distance(y, scale), mean_and_distance(x, scale)))
    lo, hi = np.percentile(differences, [2.5, 97.5], axis=0)
    for k, what in enumerate(("mean position", "distance between the parties")):
        out(f"  {label} {what:47s}{va[k]:5.2f} {vb[k]:5.2f} {vb[k] - va[k]:+5.2f} [{lo[k]:+.2f}, {hi[k]:+.2f}]   n {len(a)}/{len(b)}")

save("\n".join(lines), "tab21_federal_results.txt")

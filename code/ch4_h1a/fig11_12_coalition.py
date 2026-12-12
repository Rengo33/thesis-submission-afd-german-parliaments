"""Figures 11 and 12 (fig:h1a-coalition, fig:h1a-roles; one file, ch4-h1a-coalition, panel (a) for Figure 11 and
panel (b) for Figure 12) and the numbers of Section 4.2.1 on changes of government.

Unit: a directed pair of established parties (i about j), both seated in the year before and the year after the
election. Outcome, as in the main result: share of i's speeches naming j that criticise j; pairs with ten or more such
speeches in each year. A party's role (government or opposition) in a window is that of most of its speeches. Change
per pair, year after minus year before; mean over the pairs of one election
weighted by i's speeches, so that every parliament or election counts once. Dots: elections; lines: t intervals.
Also: the change at entry in parliaments with and without a change of the governing parties (governing parties with
20 or more speeches in the window).

Writes out/tables/fig11_12_coalition.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
import common as h
from common import AFTER, BEFORE, G, MP, OUT, STATES, fmt, mean_ci, welch

MIN_NAMING = 10
lines = []


def out(text=""):
    print(text)
    lines.append(text)


def relation(i_governs, j_governs):
    if i_governs and j_governs:
        return "partner"
    if i_governs:
        return "gov>opp"
    if j_governs:
        return "opp>gov"
    return "opp>opp"


def pairs(s, e):
    """One row per directed pair of seated parties around quarter e."""
    parties = h.seated(s, e)
    windows = [MP[s][(MP[s].q - e).between(*w)] for w in (BEFORE, AFTER)]
    if any(w.q.nunique() < 3 for w in windows):
        return pd.DataFrame()
    governs = [w.groupby("party").gov.mean() > .5 for w in windows]
    rows = []
    for i in parties:
        own = [w[w.party == i] for w in windows]
        for j in parties:
            if i == j:
                continue
            rows.append({"s": s, "e": e, "i": i, "j": j,
                         "r0": relation(governs[0][i], governs[0][j]), "r1": relation(governs[1][i], governs[1][j]),
                         "n": (len(own[0]) + len(own[1])) / 2,
                         **{f"named{k}": sum(j in t for t in own[k].named) for k in (0, 1)},
                         **{f"crit{k}": sum(j in t for t in own[k].critd) for k in (0, 1)}})
    return pd.DataFrame(rows)


def per_election(d):
    d = d[(d.named0 >= MIN_NAMING) & (d.named1 >= MIN_NAMING)]
    return d.groupby(["s", "e"]).apply(
        lambda z: np.average(100 * (z.crit1 / z.named1 - z.crit0 / z.named0), weights=z.n))


def same_roles(d):
    return d[d.r0 == d.r1]


entry = pd.concat([pairs(s, G[s]) for s in STATES], ignore_index=True)
ordinary = pd.concat([pairs(s, h.term_quarter(t)) for s, t in h.ORDINARY], ignore_index=True)

panel_a = [("AfD entry, all pairs", per_election(entry), ps.BLUE),
           ("AfD entry, same roles", per_election(same_roles(entry)), ps.BLUE),
           ("Ordinary elections, all pairs", per_election(ordinary), ps.GREY),
           ("Ordinary elections, same roles", per_election(same_roles(ordinary)), ps.GREY)]
panel_b = [(label, per_election(entry[(entry.r0 == r) & (entry.r1 == r)]), ps.BLUE)
           for label, r in (("Opposition about government", "opp>gov"), ("Government about opposition", "gov>opp"),
                            ("Opposition about opposition", "opp>opp"), ("Coalition partners", "partner"))]

out("Pairs of parties: share of i's speeches naming j that criticise j, year after minus year before (percentage points)")
for label, v, _ in panel_a + panel_b:
    out(f"   {label:32s} {fmt(mean_ci(v), 2)}")
out(f"   {'AfD entry, changed roles':32s} {fmt(mean_ci(per_election(entry[entry.r0 != entry.r1])), 2)}")
out(f"   same roles, entry minus ordinary {fmt(welch(panel_a[1][1], panel_a[3][1]), 2)}")
out()
out("Change of government at entry (criticise | name, year after minus year before)")
change = h.at_entry()
unchanged = []
for s in STATES:
    governing = []
    for w in (BEFORE, AFTER):
        z = MP[s][(MP[s].q - G[s]).between(*w)].groupby("party").gov.agg(["mean", "size"])
        governing.append(frozenset(z[(z["mean"] > .5) & (z["size"] >= 20)].index))
    if governing[0] == governing[1]:
        unchanged.append(s)
    out(f"   {s:24s}{'+'.join(sorted(governing[0])):22s} -> {'+'.join(sorted(governing[1])):22s}{change[s]:+6.1f}")
out(f"   government unchanged {fmt(mean_ci(change[unchanged]))} | changed {fmt(mean_ci(change.drop(unchanged)))}")

f, axes = ps.figure(height=4.6, nrows=2)
rng = np.random.default_rng(2)
for ax, rows, letter, title in ((axes[0], panel_a, "a", "Pairs of parties, with and without changes of role"),
                                (axes[1], panel_b, "b", "AfD entry, pairs with the same roles")):
    for i, (label, v, colour) in enumerate(rows):
        m, low, high = mean_ci(v)[:3]
        ax.scatter(v, i + rng.uniform(-.13, .13, len(v)), s=14, color=colour, alpha=.35, lw=0)
        ax.errorbar(m, i, xerr=m - low, fmt="D", color=colour, ms=5, lw=1.6, capsize=2.5, mec="white")
        ax.text(1.0, i, f"{m:+.1f}".replace("-", "−"), transform=ax.get_yaxis_transform(), va="center", ha="right", fontsize=8)
    ps.zero_line(ax, horizontal=False)
    ax.set_yticks(range(len(rows)), [f"{label} ({len(v)})" for label, v, _ in rows])
    ax.invert_yaxis()
    ps.panel(ax, letter, title)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Change in the share of speeches naming the other party that criticise it,\nyear after minus year before (percentage points)")
    lo, hi = ax.get_xlim()
    ax.set_xlim(lo, hi + .08 * (hi - lo))
ps.save(f, "ch4-h1a-coalition", OUT / "figures")

(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig11_12_coalition.txt").write_text("\n".join(lines) + "\n")

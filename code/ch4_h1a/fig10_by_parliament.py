"""Figure 10 (fig:h1a-by-parliament, ch4-h1a-four): the change in criticism among the established parties at entry.

(a) Year after minus year before entry in each of the sixteen state parliaments, with the mean and its t interval over
parliaments. (b) The mean against two benchmarks: the sixteen ordinary elections of 2009 to 2013, and the supplementary
difference-in-differences comparison with the parliaments not yet entered (reference: the last quarter before entry;
comparison parliaments not yet entered by the end of the first year; delete-one-parliament jackknife as in Table 26).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
import common as h
from common import OUT, mean_ci

SHORT = {"Baden-Württemberg": "Baden-Württ.", "Mecklenburg-Vorpommern": "Mecklenburg-W. Pom.",
         "Nordrhein-Westfalen": "N. Rhine-Westphalia", "Rheinland-Pfalz": "Rhineland-Palat.", "Schleswig-Holstein": "Schleswig-Holst."}


def signed(x):
    return f"{x:.1f}".replace("-", "−")


by_parliament = h.at_entry().sort_values(ascending=False)
entry = mean_ci(by_parliament)
ordinary = mean_ci(h.at_ordinary())
est, se, lo, hi, p, n, falls = h.jackknife((-1, -1), h.AFTER)
compared = (est, lo, hi, p, falls, n)
for label, r in (("entry", entry), ("ordinary elections", ordinary), ("DiD, reference Q-1", compared)):
    print(f"{label:20s} {h.fmt(r)}")

f, (a, b) = ps.figure(height=3.3, ncols=2, gridspec_kw={"width_ratios": [1.25, 1]})
y = np.arange(len(by_parliament))
a.barh(y, by_parliament.values, color="0.2", height=.72)
a.axvspan(entry[1], entry[2], color=ps.BLUE, alpha=.13, lw=0)
a.axvline(entry[0], color=ps.BLUE, lw=1)
a.text(entry[0], len(by_parliament) - .35, f"Mean {signed(entry[0])}", color=ps.BLUE, ha="left", fontsize=7.5)
a.set_yticks(y, [SHORT.get(s, h.NAME[s]) for s in by_parliament.index])
a.set_ylim(-.6, len(by_parliament) - .2)
ps.zero_line(a, horizontal=False)
a.grid(axis="y", visible=False)
a.grid(axis="x", visible=True)
a.set_xlabel("Change in percentage points")
ps.panel(a, "a", f"State parliaments: mean {signed(entry[0])} [{signed(entry[1])}, {signed(entry[2])}]")

rows = [("AfD entry", entry, ps.BLUE), ("Ordinary elections\n2009–2013", ordinary, ps.GREY),
        ("Compared with\nparliaments not\nyet entered (DiD)", compared, "0.15")]
for i, (label, r, colour) in enumerate(rows):
    b.errorbar(r[0], i, xerr=[[r[0] - r[1]], [r[2] - r[0]]], fmt="D", color=colour, ms=5, lw=1.6, capsize=3, mec="white")
    b.text(r[0], i - .3, signed(r[0]), ha="center", fontsize=7.5,
           bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
ps.zero_line(b, horizontal=False)
b.set_yticks(range(len(rows)), [r[0] for r in rows])
b.set_ylim(2.6, -.7)
b.grid(axis="y", visible=False)
b.grid(axis="x", visible=True)
b.set_xlabel("Change in percentage points")
ps.panel(b, "b", "Mean and benchmarks")
ps.save(f, "ch4-h1a-four", OUT / "figures")

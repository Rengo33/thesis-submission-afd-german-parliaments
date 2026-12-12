"""Table 14 (tab:h1b-reactions, Section 4.2.2): applause and interjections received by AfD and other opposition speakers, first year.

Section 4.2.2 and Chapter 5. State parliaments, the four quarters after the AfD's first sitting. Speakers: the AfD, or
another opposition party (established parties out of government). Reacting party: governing or opposition (not the
speaker's own, not the AfD). Rate per 10,000 words and reacting party, per parliament with at least 20,000 words; mean
over the parliaments with a rate for both groups; difference AfD minus other opposition, paired by parliament, with a
95 percent t interval. Writes out/tables/tab14_h1b_reactions.txt.
"""
from scipy import stats

import common as c

x = c.reactions()
x = x[(x.chamber == "landtag") & x.eqt.between(1, 4) & (x.afd_seated == 1)]
afd = x[x.rel == "to AfD"]
other = x[(x.party != "AfD") & (x.in_gov == 0) & ~x.rel.isin(["own", "from AfD"])]
lines = [f"{'Reaction':14s}{'From':20s}{'AfD':>6s}{'Other opp.':>12s}  {'Difference [95% CI]':24s}{'n':>4s}{'p':>8s}"]
for y, reaction in (("app", "Applause"), ("int", "Interjections")):
    for governs, source in ((True, "Governing parties"), (False, "Opposition parties")):
        a = c.rate(afd[afd.sg == governs], [], y)
        o = c.rate(other[other.sg == governs], [], y)
        ix = a.index.intersection(o.index)
        d = a[ix] - o[ix]
        lo, hi = stats.t.interval(0.95, len(d) - 1, d.mean(), stats.sem(d))
        lines.append(f"{reaction:14s}{source:20s}{a[ix].mean():6.1f}{o[ix].mean():12.1f}  "
                     f"{d.mean():+5.1f} [{lo:+5.1f}, {hi:+5.1f}]{'':7s}{len(d):4d}{stats.ttest_1samp(d, 0).pvalue:8.4f}")
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "tab14_h1b_reactions.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

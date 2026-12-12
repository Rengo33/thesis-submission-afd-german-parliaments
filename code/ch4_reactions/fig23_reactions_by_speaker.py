"""Figure 23 (ch4-bm-afd-reactions): applause and interjections for AfD speakers and other opposition speakers.

Section 4.3.2. All quarters with the AfD seated. Speakers: the AfD, or another opposition party (established parties
out of government). Reacting party: a governing or an opposition party (not the speaker's own, not the AfD). Rate per
10,000 words of the speaker and per reacting party, per parliament with at least 20,000 words; (a, b) mean over state
parliaments with 95 percent t intervals, (c, d) the federal parliament. The gap of AfD minus other opposition, paired by
parliament (state parliaments), is written to out/tables/fig23_reactions_by_speaker.txt.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import common as c
import style as ps

x = c.reactions()
x = x[x.afd_seated == 1]
groups = {
    "other_opposition": x[(x.party != "AfD") & (x.in_gov == 0) & ~x.rel.isin(["own", "from AfD"])],
    "afd": x[x.rel == "to AfD"],
}
SPEAKERS = [("other_opposition", ps.LIGHT, "Speaker from another opposition party"), ("afd", ps.PARTY["AfD"], "Speaker from the AfD")]

f = plt.figure(figsize=(ps.WIDTH, 2.5), layout="constrained")
sub = f.subfigures(1, 2, wspace=0.04)
lines = []
for s, chamber, name, letters in zip(sub, ("landtag", "bundestag"), ("State parliaments", "Federal parliament"), ("ab", "cd")):
    s.suptitle(name, fontsize=9)
    axs = s.subplots(1, 2)
    for ax, y, letter, title in zip(axs, ("app", "int"), letters, ("Applause", "Interjections")):
        rates = {}
        for j, (g, colour, label) in enumerate(SPEAKERS):
            d = groups[g][groups[g].chamber == chamber]
            v = [c.rate(d[d.sg == governs], [], y) for governs in (True, False)]
            rates[g] = v
            e = [stats.t.ppf(0.975, len(q) - 1) * q.std() / len(q) ** 0.5 if len(q) > 1 else 0 for q in v]
            ax.bar(np.arange(2) + (j - 0.5) * 0.38, [q.mean() for q in v], 0.36, color=colour, label=label,
                   yerr=e if chamber == "landtag" else None, error_kw=dict(lw=0.7, ecolor="0.3"), zorder=2)
            for k, q in enumerate(v):
                ax.annotate(f"{q.mean():.1f}", (k + (j - 0.5) * 0.38, q.mean() + e[k]), xytext=(0, 1.5),
                            textcoords="offset points", ha="center", fontsize=6.5)
        for k, who in enumerate(("governing", "opposition")):
            other, afd = rates["other_opposition"][k], rates["afd"][k]
            line = f"{name:18s} {title:8s} {who:10s} reacts: other opposition {other.mean():5.1f}, AfD {afd.mean():5.1f}"
            if chamber == "landtag":
                ix = afd.index.intersection(other.index)
                gap = afd[ix] - other[ix]
                lo, hi = stats.t.interval(0.95, len(gap) - 1, gap.mean(), stats.sem(gap))
                line += f", paired gap {gap.mean():+5.1f} [{lo:+5.1f}, {hi:+5.1f}] parliaments {len(gap)}"
            lines.append(line)
        ax.set_xticks([0, 1], ["Government\nreacts", "Opposition\nreacts"], fontsize=7.5)
        ax.tick_params(axis="x", length=0)
        ax.tick_params(axis="y", labelsize=7.5)
        ax.margins(y=0.14)
        ax.set_title(f"({letter}) {title}", fontsize=8.5)
    if chamber == "landtag":
        axs[0].set_ylabel("Per 10,000 words", fontsize=8)
        handles = axs[0].get_legend_handles_labels()[0]
ps.legend_above(f, ncol=2, handles=handles)
ps.save(f, "ch4-bm-afd-reactions", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig23_reactions_by_speaker.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

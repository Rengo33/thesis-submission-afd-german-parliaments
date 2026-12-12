"""Figure 22 (ch4-bm-benchmarks-all): the AfD against three benchmarks over all quarters with the AfD seated, 2014-2026.

Section 4.3.2. Mentions by the established parties. (a, b) State parliaments: mean over parliaments with at least 20
mentions of both groups, gap with a 95 percent t interval over parliaments. (c, d) Federal parliament: pooled over
mentions. Numbers on the right: AfD minus comparison group in points; all values in out/tables/fig22_benchmarks_all_quarters.txt.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

import common as c
import style as ps

LABELS = ["Other opposition\nparties", "CDU/CSU or SPD\nin opposition", "Governing parties,\nnamed by opposition"]

f = plt.figure(figsize=(ps.WIDTH, 2.15), layout="constrained")
sub = f.subfigures(1, 2, wspace=0.03, width_ratios=[1.3, 1])
axs = np.concatenate([s.subplots(1, 2) for s in sub])
lines = []
for j, (chamber, name) in enumerate((("landtag", "State parliaments"), ("bundestag", "Federal parliament"))):
    sub[j].suptitle(name, fontsize=9)
    p = c.mentions(chamber)
    p = p[p.seat == 1]
    for k, (y, title) in enumerate((("crit", "Criticised"), ("hostile", "Hostile tone"))):
        ax = axs[2 * j + k]
        groups = c.benchmarks(p)
        for i, (label, comparison, afd) in enumerate(groups):
            if chamber == "landtag":
                mb, ma, gap, half, n = c.paired_gap(comparison, afd, y)
                interval = f"[{gap - half:+5.1f}, {gap + half:+5.1f}]  parliaments {n}"
            else:
                mb, ma = 100 * comparison[y].mean(), 100 * afd[y].mean()
                gap = ma - mb
                interval = f"mentions {len(comparison)}, {len(afd)}"
            ax.plot([mb, ma], [i, i], color=ps.LIGHT, lw=2, zorder=1)
            ax.scatter(mb, i, s=30, color="white", edgecolor="0.3", lw=1.2, zorder=3)
            ax.scatter(ma, i, s=30, color=ps.PARTY["AfD"], zorder=3)
            ax.text(1.0, i, c.signed(gap), transform=ax.get_yaxis_transform(), va="center", ha="right", fontsize=7)
            lines.append(f"{name:18s} {title:12s} {label.replace(chr(10), ' '):42s} comparison {mb:5.1f}  AfD {ma:5.1f}  "
                         f"gap {gap:+5.1f} {interval}")
        ax.set_xlim(15, 118)
        ax.set_xticks([20, 40, 60, 80, 100])
        ax.spines["bottom"].set_bounds(15, 100)
        ax.set_ylim(2.5, -0.5)
        ax.set_yticks(range(3), LABELS if 2 * j + k == 0 else [""] * 3)
        ax.tick_params(axis="y", length=0, labelsize=7.5)
        ax.tick_params(axis="x", labelsize=7.5)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
        ax.set_xlabel("Share of mentions (%)", fontsize=8)
        ax.set_title(f"({'abcd'[2 * j + k]}) {title}", fontsize=8.5)
ps.legend_above(f, ncol=2, handles=[Line2D([], [], marker="o", ls="", mfc="white", mec="0.3", label="Comparison party"),
                                    Line2D([], [], marker="o", ls="", color=ps.PARTY["AfD"], label="AfD")])
ps.save(f, "ch4-bm-benchmarks-all", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig22_benchmarks_all_quarters.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

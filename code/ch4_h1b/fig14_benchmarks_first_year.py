"""Figure 14 (ch4-h1b-benchmarks-first): criticism and hostile tone towards the AfD against three benchmarks, first year.

Section 4.2.2, the test of H1b. State parliaments, mentions by the established parties in the four quarters after the
AfD's first sitting. For each benchmark: share of mentions criticising (or with hostile tone towards) the comparison
group and the AfD, mean over parliaments with at least 20 mentions of both; on the right the AfD minus the comparison
group in points, with its 95 percent interval in the table out/tables/fig14_benchmarks_first_year.txt.
"""
from matplotlib.lines import Line2D

import common as c
import style as ps

p = c.first_year(c.mentions())
f, axs = ps.figure(height=3.0, ncols=2, sharey=True)
lines = []
for ax, y, title in zip(axs, ("crit", "hostile"), ("criticised", "hostile tone")):
    groups = c.benchmarks(p)
    for i, (label, comparison, afd) in enumerate(groups):
        mb, ma, gap, half, n = c.paired_gap(comparison, afd, y)
        ax.plot([mb, ma], [i, i], color=ps.LIGHT, lw=2, zorder=1)
        ax.scatter(mb, i, s=30, color="white", edgecolor="0.3", lw=1.2, zorder=3)
        ax.scatter(ma, i, s=30, color=ps.PARTY["AfD"], zorder=3)
        ax.text(1.0, i, c.signed(gap), transform=ax.get_yaxis_transform(), va="center", ha="right", fontsize=8)
        lines.append(f"{title:13s} {label.replace(chr(10), ' '):42s} comparison {mb:5.1f}  AfD {ma:5.1f}  "
                     f"gap {gap:+5.1f} [{gap - half:+5.1f}, {gap + half:+5.1f}]  parliaments {n}")
    ax.set_xlim(15, 118)
    ax.set_xticks([20, 40, 60, 80])
    ax.spines["bottom"].set_bounds(15, 100)
    ax.set_ylim(2.5, -0.5)
    ax.set_yticks(range(3), [g[0] for g in groups])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlabel("% of mentions")
    ax.set_title(f"First year after entry:\n{title}")
ps.legend_above(f, ncol=2, handles=[Line2D([], [], marker="o", ls="", mfc="white", mec="0.3", label="Comparison party"),
                                    Line2D([], [], marker="o", ls="", color=ps.PARTY["AfD"], label="AfD")])
ps.save(f, "ch4-h1b-benchmarks-first", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig14_benchmarks_first_year.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

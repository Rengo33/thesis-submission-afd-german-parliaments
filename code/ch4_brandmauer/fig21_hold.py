"""Figure 21 (Section 4.3.2): criticism and hostile tone in mentions of the AfD and of the established parties,
2018-2026.

Mentions by the established parties, by year, pooled over mentions (larger parliaments carry more weight), 95 percent
normal intervals. (a) State parliaments, (b) federal parliament.
"""
import pandas as pd
from matplotlib.lines import Line2D

from common import binomial_half, connect, ps, write_table
from config import ESTABLISHED, OUT

con = connect()
mentions = pd.read_sql("SELECT chamber, year, party, target, crit, hostile FROM pair WHERE year >= 2018", con)
mentions = mentions[mentions.party.isin(ESTABLISHED) & (mentions.target.isin(ESTABLISHED) | (mentions.target == "AfD"))]
mentions["afd"] = mentions.target == "AfD"
BLUE = ps.PARTY["AfD"]

f, axes = ps.figure(height=2.9, ncols=2, sharey=True)
rows = {}
for ax, chamber, letter, title in ((axes[0], "landtag", "a", "State parliaments"), (axes[1], "bundestag", "b", "Federal parliament")):
    ax.axvspan(2020.25, 2022, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
    ax.text(2020.35, 99, "Pandemic", fontsize=8, color="0.4", va="top")
    if chamber == "bundestag":
        ax.axvspan(2021.95, 2024.85, color=ps.SHADE, lw=0, zorder=0)
        ax.text(2022.1, 22, "Traffic-light\ncoalition", fontsize=8, color="0.4", va="bottom")
    own = mentions[mentions.chamber == chamber]
    for afd, colour in ((True, BLUE), (False, ps.GREY)):
        for outcome, style in (("crit", "-"), ("hostile", ":")):
            by_year = own[own.afd == afd].groupby("year")[outcome]
            share = by_year.mean()
            mean = share * 100
            half = binomial_half(share, by_year.size())
            ax.plot(mean.index, mean, color=colour, ls=style, marker="o")
            ax.fill_between(mean.index, mean - half, mean + half, color=colour, alpha=0.13, lw=0)
            rows[f"{chamber} {'AfD' if afd else 'established'} {outcome}"] = mean.round(1)
    ps.panel(ax, letter, title)
    ax.set_ylim(20, 100)
    ax.set_xticks(range(2018, 2027, 2))
    ax.set_xlim(2017.6, 2026.4)
axes[0].set_ylabel("Mentions by established parties (%)\n(axis starts at 20)")
ps.legend_above(f, ncol=4, handles=[Line2D([], [], color=BLUE, marker="o", label="AfD, criticised"),
                                    Line2D([], [], color=BLUE, ls=":", marker="o", label="AfD, hostile"),
                                    Line2D([], [], color=ps.GREY, marker="o", label="Established parties, criticised"),
                                    Line2D([], [], color=ps.GREY, ls=":", marker="o", label="Established parties, hostile")])
ps.save(f, "ch4-bm-hold", OUT / "figures")
write_table("fig21_hold", pd.DataFrame(rows).to_string())

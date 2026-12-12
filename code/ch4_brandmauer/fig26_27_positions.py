"""Figures 26 and 27 (Section 4.3.3), the position numbers of Sections 4.2.3 and 4.3.3 and of Table 16: positions by
party, 2009-2026, state parliaments (Figure 26) and federal parliament (Figure 27).

(a) Left-right, (b) immigration: mean position of a party's speeches with a clear position, by year, normal 95 percent
interval over speeches. A year counts with at least 40 such speeches (state parliaments) or 20 (federal parliament); a
year with fewer breaks the line.
"""
import pandas as pd

from common import ENTRY_FEDERAL, coalition_bar, connect, ps, shade_state, write_table
from config import OUT

PARTIES = ["CDU", "SPD", "GRUENE", "LINKE", "FDP", "AfD"]
SCALES = (("lr", "lr_ok", "a", "Left–right", "0 left – 4 right"), ("imm", "imm_pos_ok", "b", "Immigration", "0 open – 4 restrictive"))

con = connect()
means = {}
for chamber, name, minimum in (("landtag", "ch4-bm-positions-lt", 40), ("bundestag", "ch4-bm-positions-bt", 20)):
    f, axes = ps.figure(height=3.6, nrows=2, sharex=True)
    for ax, (scale, flag, letter, title, label) in zip(axes, SCALES):
        speeches = pd.read_sql(f"SELECT party, year, {scale} AS position FROM speech WHERE chamber = '{chamber}' AND {flag} = 1", con)
        for party in PARTIES:
            by_year = speeches[speeches.party == party].groupby("year").position.agg(["mean", "std", "size"])
            by_year = by_year[by_year["size"] >= minimum]
            by_year = by_year.reindex(range(by_year.index.min(), by_year.index.max() + 1))
            half = 1.96 * by_year["std"] / by_year["size"] ** 0.5
            ax.plot(by_year.index, by_year["mean"], color=ps.PARTY[party], marker="o", ms=2.6, lw=1.3, label=ps.NAME[party])
            ax.fill_between(by_year.index, by_year["mean"] - half, by_year["mean"] + half, color=ps.PARTY[party], alpha=0.12, lw=0)
            means[chamber, scale, party] = by_year["mean"]
        ax.set_ylim(0, 4)
        ax.set_yticks(range(5))
        ax.set_xlim(2008.2, 2026.8)
        ax.set_xticks(range(2010, 2027, 2))
        ax.set_ylabel(label)
        ps.panel(ax, letter, title)
        if chamber == "landtag":
            if letter == "a":
                shade_state(ax, 3.9)
            else:
                ax.axvspan(2014, 2018.9, color=ps.SHADE, lw=0, zorder=0)
                ax.axvspan(2020.25, 2022, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
        else:
            ps.entry_line(ax, ENTRY_FEDERAL)
            ax.axvspan(2020.25, 2022, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
            if letter == "a":
                ax.text(ENTRY_FEDERAL + 0.15, 3.9, "AfD enters", fontsize=8, color="0.3", va="top")
                ax.text(2020.35, 3.9, "Pandemic", fontsize=8, color="0.4", va="top")
                coalition_bar(ax)
    ps.legend_above(f, ncol=6, handles=axes[0].get_legend_handles_labels()[0])
    ps.save(f, name, OUT / "figures")

table = pd.DataFrame(means).round(2)
cdu_state, fdp_federal = table["landtag", "imm", "CDU"], table["bundestag", "imm", "FDP"]
cdu_federal, afd_federal = table["bundestag", "imm", "CDU"], table["bundestag", "imm", "AfD"]
numbers = [
    f"State parliaments, CDU/CSU on immigration: 2017 {cdu_state[2017]:.2f}, 2022 {cdu_state[2022]:.2f}, 2025 {cdu_state[2025]:.2f}",
    f"Federal parliament, FDP on immigration: 2022 {fdp_federal[2022]:.2f}, 2025 {fdp_federal[2025]:.2f}",
    f"Federal parliament, AfD minus CDU/CSU on immigration, 2024: {afd_federal[2024] - cdu_federal[2024]:.2f}",
    f"State parliaments, CDU/CSU on immigration: 2014 {cdu_state[2014]:.2f}, 2017 {cdu_state[2017]:.2f}, change {cdu_state[2017] - cdu_state[2014]:+.2f}",
]
write_table("fig26_27_positions", "\n".join(numbers) + "\n\n" + table.to_string())

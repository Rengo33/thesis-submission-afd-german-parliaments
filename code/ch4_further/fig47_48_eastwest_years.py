"""Figures 47 and 48 (Appendix H.3) and the numbers of its text: East and West over the years. East: the five eastern
states and Berlin.

Figure 47: share of hostile mentions of the AfD by all other parties while it is seated, by year; mean over parliaments
with at least 20 mentions, years with at least three parliaments, t interval. Figure 48: mean position of CDU/CSU speeches
on immigration with a clear position, by year (at least 20 speeches), and the AfD's (at least 40).
"""
import pandas as pd
from scipy import stats

from common import EAST_BERLIN, connect, ps, t_interval, write_table
from config import OUT

con = connect()
lines = []

mentions = pd.read_sql("SELECT state, year, hostile FROM pair WHERE chamber = 'landtag' AND target = 'AfD' "
                       "AND party <> 'AfD' AND afd_seated = 1", con)
cells = mentions.groupby(["state", "year"]).hostile.agg(["mean", "size"])
by_year = (cells[cells["size"] >= 20]["mean"] * 100).unstack()
east = by_year.index.isin(EAST_BERLIN)
f, ax = ps.figure(height=2.8)
for region, rows, style, colour in (("East", east, "-", ps.PURPLE), ("West", ~east, "--", ps.ORANGE)):
    region_years = by_year[rows].loc[:, by_year[rows].notna().sum() >= 3]
    summary = pd.DataFrame({year: t_interval(region_years[year]) for year in region_years}, index=["mean", "half", "n"]).T
    ax.plot(summary.index, summary["mean"], color=colour, ls=style, marker="o", label=region)
    ax.fill_between(summary.index, summary["mean"] - summary["half"], summary["mean"] + summary["half"], color=colour, alpha=0.12, lw=0)
    lines.append(f"{region}, hostile mentions of the AfD by year: {summary['mean'].round(1).to_dict()}")
ax.set_xlim(2014.5, 2026.5)
ax.set_xticks(range(2014, 2027, 3))
ax.set_ylabel("Hostile tone when naming the AfD (%)")
ps.legend_above(ax, ncol=2, handlelength=3)
ps.save(f, "ch4-fur-eastwest-years", OUT / "figures")
for year in (2019, 2024, 2025, 2026):
    west, eastern = by_year.loc[~east, year].dropna(), by_year.loc[east, year].dropna()
    interval = stats.ttest_ind(west, eastern, equal_var=False).confidence_interval()
    lines.append(f"{year}: West {west.mean():.1f}, East {eastern.mean():.1f}, West minus East {west.mean() - eastern.mean():+.1f} "
                 f"[{interval.low:+.1f}, {interval.high:+.1f}] (Welch)")

positions = pd.read_sql("SELECT state, party, year, imm FROM speech WHERE chamber = 'landtag' AND imm_pos_ok = 1 "
                        "AND party IN ('CDU', 'AfD')", con)
cdu = positions[positions.party == "CDU"]
f, ax = ps.figure(height=2.8)
for region, rows, style in (("CDU East", cdu.state.isin(EAST_BERLIN), "-"), ("CDU West", ~cdu.state.isin(EAST_BERLIN), "--")):
    years = cdu[rows].groupby("year").imm.agg(["mean", "size"])
    years = years[years["size"] >= 20]
    ax.plot(years.index, years["mean"], color=ps.PARTY["CDU"], ls=style, marker="o", label=region)
    lines.append(f"{region}, position on immigration by year: {years['mean'].round(2).to_dict()}")
afd = positions[positions.party == "AfD"].groupby("year").imm.agg(["mean", "size"])
afd = afd[afd["size"] >= 40]["mean"]
ax.plot(afd.index, afd, color=ps.PARTY["AfD"], lw=1.2, alpha=0.7, label="AfD (all)")
ax.set_xlim(2008.2, 2026.8)
ax.set_xticks(range(2010, 2027, 4))
ax.set_ylabel("Position on immigration\n(0 open – 4 restrictive)")
ps.legend_above(ax, ncol=3, handlelength=3)
ps.save(f, "ch4-fur-cdu-eastwest", OUT / "figures")
write_table("fig47_48_eastwest_years", "\n".join(lines))

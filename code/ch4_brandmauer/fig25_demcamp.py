"""Figure 25 (Section 4.3.2): speeches that set the democratic parties apart from extremists, 2009-2026.

Share of speeches by all parties except the AfD that the decision model flags as distinguishing the democratic parties
from extremist forces. State parliaments: mean over parliaments with at least 20 speeches per year, interval of the
deviations from each parliament's own mean. Federal parliament: years with at least 30 speeches, 95 percent interval from
a bootstrap over sitting days.
"""
import numpy as np
import pandas as pd

from common import connect, ps, within, write_table, year_ticks
from config import OUT

rng = np.random.default_rng(1)
con = connect()
speeches = pd.read_sql("SELECT chamber, state, date, year, demcamp5 FROM speech WHERE party <> 'AfD'", con)

f, ax = ps.figure(height=2.8)
state = speeches[speeches.chamber == "landtag"]
cells = state.groupby(["state", "year"]).demcamp5.agg(["mean", "size"])
mean, half = within(cells[cells["size"] >= 20]["mean"].unstack() * 100)
ax.axvspan(2014, 2019, color=ps.SHADE, lw=0)
ax.plot(mean.index, mean, color=ps.PURPLE, marker="o")
ax.fill_between(mean.index, mean - half, mean + half, color=ps.PURPLE, alpha=0.14, lw=0)

federal = speeches[speeches.chamber == "bundestag"]
years = {}
for year, own in federal.groupby("year"):
    if len(own) >= 30:
        days = own.groupby("date").demcamp5.agg(["sum", "count"]).values
        pick = rng.integers(0, len(days), (400, len(days)))
        draws = days[pick, 0].sum(1) / days[pick, 1].sum(1) * 100
        years[year] = (own.demcamp5.mean() * 100, *np.percentile(draws, [2.5, 97.5]))
federal_years = pd.DataFrame(years, index=["mean", "low", "high"]).T
ax.plot(federal_years.index, federal_years["mean"], color=ps.ORANGE, marker="o")
ax.fill_between(federal_years.index, federal_years["low"], federal_years["high"], color=ps.ORANGE, alpha=0.14, lw=0)
ax.set_ylim(0)
ax.text(2014.1, ax.get_ylim()[1] * 0.95, "AfD enters the state parliaments", fontsize=8, color="0.4", va="top")
ax.text(2023.4, 11.5, "Federal parliament", color=ps.ORANGE, ha="right")
ax.text(2022.3, mean[2022] - 2.0, "State parliaments", color=ps.PURPLE)
ax.set_ylabel("Speeches that set the democratic\nparties apart from extremists (%)")
year_ticks(ax)
ps.save(f, "ch4-bm-demcamp", OUT / "figures")
write_table("fig25_demcamp", pd.DataFrame({"state parliaments": mean.round(1), "federal parliament": federal_years["mean"].round(1)}).to_string())

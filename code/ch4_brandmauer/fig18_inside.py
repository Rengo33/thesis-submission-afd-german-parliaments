"""Figure 18 (Section 4.3.1): criticism among the established parties, 2009-2026, and the numbers of its paragraphs.

Speeches of the established parties that criticise another established party, of the speeches naming one and of all
speeches. (a) State parliaments: mean over parliaments with at least 20 speeches per year, interval of the deviations
from each parliament's own mean. (b) Federal parliament: share of speeches with a normal interval.
"""
import pandas as pd

from common import ENTRY_FEDERAL, binomial_half, connect, ps, shade_state, within, write_table, year_ticks
from config import ESTABLISHED, OUT

con = connect()
speeches = pd.read_sql("SELECT sid, chamber, state, year, party FROM speech", con)
pairs = pd.read_sql("SELECT sid, party, target, crit FROM pair", con)
among = pairs[pairs.party.isin(ESTABLISHED) & pairs.target.isin(ESTABLISHED)]
speeches = speeches[speeches.party.isin(ESTABLISHED)]
speeches = speeches.assign(names=speeches.sid.isin(among.sid), crit=speeches.sid.isin(among.sid[among.crit == 1]))

DARK, LIGHT = "0.13", "0.55"
f, (a, b) = ps.figure(height=3.0, ncols=2, sharey=True)
rows = {}
state = speeches[speeches.chamber == "landtag"]
counts = state.groupby(["state", "year"]).agg(n=("sid", "size"), names=("names", "sum"), crit=("crit", "sum"))
for share, colour, label in (((100 * counts.crit / counts.names)[counts.names >= 20], DARK, "When naming another established party"),
                             ((100 * counts.crit / counts.n)[counts.n >= 20], LIGHT, "All speeches")):
    mean, half = within(share.unstack())
    a.plot(mean.index, mean, color=colour, marker="o", label=label)
    a.fill_between(mean.index, mean - half, mean + half, color=colour, alpha=0.14, lw=0)
    rows[f"state: {label}"] = mean.round(1)
shade_state(a, 97)
ps.panel(a, "a", "State parliaments")

federal = speeches[speeches.chamber == "bundestag"]
for subset, colour, label in ((federal[federal.names], DARK, "When naming another established party"), (federal, LIGHT, "All speeches")):
    by_year = subset.groupby("year").crit.agg(["mean", "size"])
    mean = 100 * by_year["mean"]
    half = binomial_half(by_year["mean"], by_year["size"])
    b.plot(mean.index, mean, color=colour, marker="o")
    b.fill_between(mean.index, mean - half, mean + half, color=colour, alpha=0.14, lw=0)
    rows[f"federal: {label}"] = mean.round(1)
ps.entry_line(b, ENTRY_FEDERAL)
b.text(ENTRY_FEDERAL + 0.15, 97, "AfD enters", fontsize=8, color="0.3", va="top")
b.axvspan(2020.25, 2022, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
b.text(2020.35, 90, "Pandemic", fontsize=8, color="0.4", va="top")
ps.panel(b, "b", "Federal parliament")
for ax in (a, b):
    ax.set_ylim(0, 100)
    ax.set_xlim(2008.2, 2026.8)
    year_ticks(ax)
a.set_ylabel("Speeches criticising another\nestablished party (%)")
ps.legend_above(f, ncol=2)
ps.save(f, "ch4-bm-inside", OUT / "figures")
write_table("fig18_inside", pd.DataFrame(rows).to_string())

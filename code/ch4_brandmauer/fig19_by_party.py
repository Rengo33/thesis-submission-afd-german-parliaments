"""Figure 19 (Section 4.3.1): criticism of the other established parties by party, 2009-2026.

Share of a party's speeches naming another established party that criticise one. (a) State parliaments: mean over
parliaments with at least 20 such speeches of the party per year, interval of the deviations from each parliament's own
mean. (b) Federal parliament: years with at least 100 such speeches, 95 percent interval from a bootstrap over sitting
days; the bar above each panel shows the federal coalition.
"""
import matplotlib.transforms as transforms
import numpy as np
import pandas as pd

from common import ENTRY_FEDERAL, FIVE, coalition_bar, connect, ps, within, write_table
from config import ESTABLISHED, OUT

rng = np.random.default_rng(1)


def bootstrap_days(speeches, column, draws=400):
    """Shares of `column` in `draws` resamples of the sitting days."""
    days = speeches.groupby("date")[column].agg(["sum", "count"]).values
    pick = rng.integers(0, len(days), (draws, len(days)))
    return days[pick, 0].sum(1) / days[pick, 1].sum(1)


def cut_axis(ax, zero, low):
    """Broken y-axis: a tick "0" at `zero`, a break mark, and the real scale from `low` to 100."""
    ax.set_ylim(zero, 100)
    ax.set_yticks([zero] + list(range(low, 101, 10)), ["0"] + [str(v) for v in range(low, 101, 10)])
    middle = (zero + low) / 2
    blend = transforms.blended_transform_factory(ax.transAxes, ax.transData)
    ax.add_patch(ps.plt.Rectangle((-0.03, middle - 1.2), 0.06, 2.4, transform=blend, color="white", lw=0, clip_on=False, zorder=5))
    for dy in (-1.2, 1.2):
        ax.plot([-0.03, 0.03], [middle + dy - 0.8, middle + dy + 0.8], transform=blend, color="0.2", lw=0.8, clip_on=False, zorder=6)


con = connect()
speeches = pd.read_sql("SELECT sid, chamber, state, date, year, party FROM speech", con)
pairs = pd.read_sql("SELECT sid, party, target, crit FROM pair", con)
among = pairs[pairs.party.isin(ESTABLISHED) & pairs.target.isin(ESTABLISHED)]
naming = speeches[speeches.sid.isin(among.sid)].copy()
naming["crit"] = naming.sid.isin(among.sid[among.crit == 1]).astype(float)

f = ps.plt.figure(figsize=(ps.WIDTH, 3.18), layout="constrained")
rows_of_panels = f.subfigures(2, 1, hspace=0.06)
axes = np.array([sub.subplots(1, 5, sharey=True) for sub in rows_of_panels])
for sub, title in zip(rows_of_panels, ("(a) State parliaments", "(b) Federal parliament")):
    sub.suptitle(title, x=0.0, ha="left", fontsize=9)
rows = {}
for ax, party in zip(axes[0], FIVE):
    own = naming[(naming.chamber == "landtag") & (naming.party == party)]
    cells = own.groupby(["state", "year"]).crit.agg(["mean", "size"])
    mean, half = within(cells[cells["size"] >= 20]["mean"].unstack() * 100)
    ax.plot(mean.index, mean, color=ps.PARTY[party], marker="o", ms=2.6)
    ax.fill_between(mean.index, mean - half, mean + half, color=ps.PARTY[party], alpha=0.15, lw=0)
    ax.axvspan(2014, 2018.9, color=ps.SHADE, lw=0, zorder=0)
    ax.set_title(ps.NAME[party])
    rows[f"state {party}"] = mean.round(1)
for ax, party in zip(axes[1], FIVE):
    own = naming[(naming.chamber == "bundestag") & (naming.party == party)]
    own = own.groupby("year").filter(lambda y: len(y) >= 100)
    years = {}
    for year, speeches_of_year in own.groupby("year"):
        if len(speeches_of_year) >= 30:
            draws = bootstrap_days(speeches_of_year, "crit") * 100
            years[year + 0.5] = (speeches_of_year.crit.mean() * 100, *np.percentile(draws, [2.5, 97.5]))
    z = pd.DataFrame(years, index=["mean", "low", "high"]).T
    if party == "FDP":
        z = z.reindex(sorted(set(z.index) | {2015.5}))     # not seated 2013-2017: break the line
    ax.plot(z.index, z["mean"], color=ps.PARTY[party], marker="o", ms=2.6)
    ax.fill_between(z.index, z["low"].astype(float), z["high"].astype(float), color=ps.PARTY[party], alpha=0.15, lw=0)
    ps.entry_line(ax, ENTRY_FEDERAL)                       # party names only above row (a)
    rows[f"federal {party}"] = z["mean"].rename(lambda y: int(y)).round(1)
for ax in axes.flat:
    ax.set_xticks([2010, 2018, 2026])
    ax.set_xlim(2008.6, 2027)
for ax in axes[0]:
    cut_axis(ax, 40, 50)
for ax in axes[1]:
    cut_axis(ax, 30, 40)
    coalition_bar(ax)
for ax in axes[:, 0]:
    ax.set_ylabel("Critical\nspeeches (%)")
axes[0, 0].text(2014.1, 97, "AfD\nenters", fontsize=7, color="0.3", va="top")
axes[1, 0].text(2018.1, 42, "AfD\nenters", fontsize=7, color="0.3", va="bottom")
ps.save(f, "ch4-bm-party", OUT / "figures")
write_table("fig19_by_party", pd.DataFrame(rows).to_string())

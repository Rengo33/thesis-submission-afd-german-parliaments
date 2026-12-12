"""Figure 28 (Section 4.4.1) and the numbers of its paragraph: East and West at entry.

(a) H1a by parliament: change in the share of speeches that criticise an established party among the speeches of the
established parties that name one, year after against year before the first sitting of the AfD (quarters -4 to -1
against 1 to 4, quarters with at least 30 such speeches, at least three on each side). (b) Hostile mentions of the AfD by
the five established parties in the first year, mean over parliaments with at least 20 mentions; bars from four
parliaments on. (c) The AfD's share of all speeches in the first year. East: the five eastern states and Berlin.
"""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from common import EAST_BERLIN, FIVE, connect, ps, t_interval, write_table
from config import ESTABLISHED, OUT

rng = np.random.default_rng(3)
con = connect()
established = ", ".join(f"'{p}'" for p in ESTABLISHED)
speeches = pd.read_sql("SELECT sid, state, party, event_quarter FROM speech WHERE chamber = 'landtag' AND corpus = 'v5_3'", con)
pairs = pd.read_sql("SELECT sid, party, target, crit, hostile FROM pair WHERE chamber = 'landtag' AND corpus = 'v5_3'", con)
among_established = pairs[pairs.party.isin(ESTABLISHED) & pairs.target.isin(ESTABLISHED)]


def h1a_change(state):
    """Criticise when naming, year after minus year before entry, in percentage points."""
    own = speeches[(speeches.state == state) & speeches.party.isin(ESTABLISHED) & speeches.event_quarter.between(-4, 4)]
    own = own[(own.event_quarter != 0) & own.sid.isin(among_established.sid)]
    own = own.assign(crit=own.sid.isin(among_established.sid[among_established.crit == 1]))
    quarters = own.groupby("event_quarter").crit.agg(["mean", "size"])
    quarters = quarters[quarters["size"] >= 30]["mean"] * 100
    before, after = quarters[quarters.index < 0], quarters[quarters.index > 0]
    return after.mean() - before.mean() if len(before) >= 3 and len(after) >= 3 else np.nan


h1a = pd.Series({state: h1a_change(state) for state in sorted(speeches.state.unique())})
first_year = pairs[pairs.party.isin(FIVE) & (pairs.target == "AfD")].merge(speeches[["sid", "state", "event_quarter"]], on="sid")
first_year = first_year[first_year.event_quarter.between(1, 4)]
first_year_speeches = speeches[speeches.event_quarter.between(1, 4)]
afd_share = first_year_speeches.groupby("state").party.apply(lambda party: (party == "AfD").mean() * 100)
regions = (("West", ps.ORANGE, False), ("East", ps.PURPLE, True))
lines = []

f, axes = ps.figure(height=2.9, ncols=3, gridspec_kw=dict(width_ratios=[1, 1.35, 1]))
ax = axes[0]
for i, (region, colour, east) in enumerate(regions):
    values = h1a[h1a.index.isin(EAST_BERLIN) == east].dropna()
    mean, half, n = t_interval(values)
    ax.scatter(i + rng.uniform(-0.12, 0.12, n), values, s=16, color=colour, alpha=0.55, lw=0)
    ax.errorbar(i + 0.3, mean, yerr=half, fmt="D", color=colour, ms=5, capsize=2.5, lw=1.6, mec="white")
    ax.text(i + 0.4, mean, f"{mean:+.1f}".replace("-", "−"), va="center", fontsize=8)
    lines.append(f"(a) H1a, {region}: {mean:+.1f} [{mean - half:+.1f}, {mean + half:+.1f}], {n} parliaments")
ps.zero_line(ax)
ax.set_xticks([0, 1], ["West (10)", "East (6)"])
ax.set_xlim(-0.4, 1.8)
ax.set_ylabel("Change in percentage points")
ps.panel(ax, "a", "H1a: criticise when naming")

ax = axes[1]
for k, (region, colour, east) in enumerate(regions):
    by_party = []
    for party in FIVE:
        own = first_year[(first_year.party == party) & (first_year.state.isin(EAST_BERLIN) == east)]
        cells = own.groupby("state").hostile.agg(["mean", "size"])
        by_party.append(t_interval(cells[cells["size"] >= 20]["mean"] * 100))
    means = [mean for mean, half, n in by_party]
    halves = [half if n >= 4 else np.nan for mean, half, n in by_party]
    ax.barh(np.arange(5) + (k - 0.5) * 0.38, means, 0.36, color=colour, label=region, zorder=2, xerr=halves,
            error_kw=dict(ecolor="0.2", lw=1, capsize=2.5))
    lines.append(f"(b) hostile mentions of the AfD, {region}: " + ", ".join(f"{ps.NAME[p]} {m:.1f} (n {n})" for p, (m, h, n) in zip(FIVE, by_party)))
ax.set_yticks(range(5), [ps.NAME[p] for p in FIVE])
ax.set_ylim(4.6, -0.6)
ax.set_xlim(0, 100)
ax.tick_params(axis="y", length=0)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", visible=True)
ax.set_xlabel("Hostile mentions of the AfD (%)")
ps.panel(ax, "b", "First year: hostile mentions of the AfD")

ax = axes[2]
for i, (region, colour, east) in enumerate(regions):
    values = afd_share[afd_share.index.isin(EAST_BERLIN) == east]
    mean, half, n = t_interval(values)
    ax.scatter(i + rng.uniform(-0.12, 0.12, n), values, s=16, color=colour, alpha=0.55, lw=0)
    ax.errorbar(i + 0.3, mean, yerr=half, fmt="D", color=colour, ms=5, capsize=2.5, lw=1.6, mec="white")
    pooled = (first_year_speeches[first_year_speeches.state.isin(EAST_BERLIN) == east].party == "AfD").mean() * 100
    lines.append(f"(c) AfD share of speeches, {region}: mean over parliaments {mean:.1f}, pooled {pooled:.1f}")
ax.set_xticks([0, 1], ["West", "East"])
ax.set_xlim(-0.4, 1.8)
ax.set_ylim(bottom=0)
ax.set_ylabel("Share of speeches (%)")
ps.panel(ax, "c", "AfD share of speeches")
for ax in (axes[0], axes[2]):
    ax.grid(axis="x", visible=False)
ps.legend_above(f, ncol=2, handles=[Line2D([], [], marker="s", ls="", ms=6, color=ps.ORANGE, label="West"),
                                    Line2D([], [], marker="s", ls="", ms=6, color=ps.PURPLE, label="East (with Berlin)")])
ps.save(f, "ch4-fur-eastwest", OUT / "figures")
write_table("fig28_eastwest", "\n".join(lines) + "\n\nH1a by parliament:\n" + h1a.round(2).to_string())

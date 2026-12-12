"""Figure 17 and the numbers of Section 4.2.3 on the agenda: speeches whose main topic is immigration, around entry.

Figure: share of speeches of the established parties and of the AfD whose main topic is immigration, by quarter since
entry (quarters -8 to 8, entry quarter left out, speeches up to March 2020); mean over parliaments with at least 20
speeches in the quarter, 95 percent t interval.
Text: first year after entry, AfD against the established parties within each parliament (20+ speeches each); change of
the established parties' share, year after minus year before, per parliament; the same per party (20+ speeches per
party and year).
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from common import FIVE, t_interval
from config import DB, ESTABLISHED, OUT

con = sqlite3.connect(DB)
speeches = pd.read_sql("SELECT state, event_quarter, party, topic FROM speech "
                       "WHERE chamber = 'landtag' AND corpus = 'v5_3' AND event_quarter BETWEEN -8 AND 8 AND event_quarter <> 0", con)
speeches["immigration"] = (speeches.topic == "immigration") * 100.0
speeches["group"] = np.where(speeches.party == "AfD", "AfD", np.where(speeches.party.isin(ESTABLISHED), "Established parties", ""))

f, ax = ps.figure(height=2.8)
lines = {}
for group, colour in (("Established parties", ps.ESTABLISHED), ("AfD", ps.PARTY["AfD"])):
    cells = speeches[speeches.group == group].groupby(["state", "event_quarter"]).immigration.agg(["mean", "size"])
    by_state = cells[cells["size"] >= 20]["mean"].unstack()
    n = by_state.notna().sum()
    mean = by_state.mean()
    half = stats.t.ppf(0.975, (n - 1).clip(lower=1)) * by_state.std() / n ** 0.5
    for side in (mean.index < 0, mean.index > 0):
        if side.any():
            ax.plot(mean.index[side], mean[side], color=colour, marker="o", label=group if side[-1] else None)
            ax.fill_between(mean.index[side], (mean - half)[side], (mean + half)[side], color=colour, alpha=0.13, lw=0)
    lines[group] = mean.round(1)
ps.entry_line(ax)
ax.set_xlim(-8.4, 8.4)
ax.set_xticks(range(-8, 9, 2))
ax.set_ylim(bottom=0)
ax.set_xlabel("Quarters since the AfD's first sitting (entry quarter left out)")
ax.set_ylabel("Speeches on immigration (%)")
ps.legend_above(ax, ncol=2)
ps.save(f, "ch4-h2-agenda", OUT / "figures")


def interval(values):
    mean, low, high, n = t_interval(values)
    return f"{mean:+.2f} [{low:+.2f}, {high:+.2f}], {n} parliaments"


report = ["By quarter (mean over parliaments, %):", pd.DataFrame(lines).to_string(), ""]
first_year = speeches[speeches.event_quarter.between(1, 4) & (speeches.group != "")]
cells = first_year.groupby(["state", "group"]).immigration.agg(["mean", "size"])
shares = cells[cells["size"] >= 20]["mean"].unstack().dropna()
gap = shares["AfD"] - shares["Established parties"]
report.append(f"First year: AfD {shares['AfD'].mean():.1f} %, established parties {shares['Established parties'].mean():.1f} %, "
              f"AfD minus established {interval(gap)}, higher for the AfD in {(gap > 0).sum()}, p {stats.ttest_1samp(gap, 0).pvalue:.4f}")
year = speeches[speeches.event_quarter.between(-4, 4)].assign(after=lambda d: d.event_quarter > 0)
established = year[year.group == "Established parties"].groupby(["state", "after"]).immigration.mean().unstack()
report.append(f"Established parties, year after minus year before: {interval(established[True] - established[False])}")
for party in FIVE:
    cells = year[year.party == party].groupby(["state", "after"]).immigration.agg(["mean", "size"])
    by_state = cells[cells["size"] >= 20]["mean"].unstack().dropna()
    report.append(f"  {ps.NAME[party]:10s} {interval(by_state[True] - by_state[False])}")
text = "\n".join(report)
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig17_agenda.txt").write_text(text + "\n")

"""Figure 45 (Appendix H.2): left-right positions of the established parties by quarter since entry.

State parliaments, quarters -8 to 8, entry quarter left out. A party is drawn in the parliaments where it holds seats
before and after entry (at least 20 speeches in the year before and in the year after); a quarter counts with at least
five placed speeches. Line: mean over parliaments; band: 95 percent t interval of the deviations of each parliament
from its own mean over the quarters shown, so that the level differences between parliaments do not widen it.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from common import FIVE
from config import DB, OUT

con = sqlite3.connect(DB)
speeches = pd.read_sql("SELECT state, party, event_quarter, lr, lr_ok FROM speech "
                       "WHERE chamber = 'landtag' AND event_quarter BETWEEN -8 AND 8 AND event_quarter <> 0", con)
year_counts = speeches[speeches.event_quarter.between(-4, 4)].assign(after=lambda d: d.event_quarter > 0) \
    .groupby(["state", "party", "after"]).size().unstack(fill_value=0)
seated_both = year_counts[(year_counts[False] >= 20) & (year_counts[True] >= 20)].index
placed = speeches[speeches.lr_ok == 1]

f, ax = ps.figure(height=3.0)
rows = {}
for party in FIVE:
    states = [s for s, p in seated_both if p == party]
    own = placed[(placed.party == party) & placed.state.isin(states)]
    cells = own.groupby(["state", "event_quarter"]).lr.agg(["mean", "size"])
    by_state = cells[cells["size"] >= 5]["mean"].unstack().sort_index(axis=1)
    mean = by_state.mean()
    deviations = by_state.sub(by_state.mean(axis=1), axis=0)
    n = deviations.notna().sum()
    half = stats.t.ppf(0.975, (n - 1).clip(lower=1)) * deviations.std() / n ** 0.5
    for side in (mean.index < 0, mean.index > 0):
        ax.plot(mean.index[side], mean[side], color=ps.PARTY[party], marker="o",
                label=f"{ps.NAME[party]} ({len(states)})" if side[0] else None)
        ax.fill_between(mean.index[side], (mean - half)[side], (mean + half)[side], color=ps.PARTY[party], alpha=0.12, lw=0)
    rows[f"{ps.NAME[party]} ({len(states)})"] = mean.round(2)
ax.set_ylim(0, 4)
ax.set_yticks(range(5), ["0 strongly left", "1", "2 centre", "3", "4 strongly right"])
ps.entry_line(ax)
ax.text(0.15, 3.75, "AfD enters", fontsize=8, color="0.3")
ax.set_xlabel("Quarters since the AfD's first sitting")
ax.set_ylabel("Left–right position (0–4)")
ps.legend_above(ax, ncol=5, title="Party (number of parliaments)", alignment="left")
ps.save(f, "ch4-h2-positions-quarters", OUT / "figures")

text = pd.DataFrame(rows).to_string()
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig45_positions_quarters.txt").write_text(text + "\n")

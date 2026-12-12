"""Figure 16 (Section 4.2.3): change in positions at entry, all established parties and by party.

Year after minus year before entry per state parliament, left-right (main test) and immigration (further outcome).
Top row: common movement of the five established parties (as in Table 15); below: each party in the parliaments where
it has at least five placed speeches in both years. Points: parliaments; diamonds: means with 95 percent t intervals.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from common import FIVE, entry_year_speeches, party_positions, pooled_changes, t_interval
from config import OUT

TOP = 0.0                       # the row of all established parties, set apart from the party rows below
FIRST_PARTY = 1.6

speeches = entry_year_speeches()
ps.plt.rcParams.update({"xtick.labelsize": 10, "ytick.labelsize": 10, "axes.unicode_minus": False})   # drawn at 5 in and included at 0.8 of the text width
f, axes = ps.figure(height=3.0, width=5.0, ncols=2, sharey=True)
rng = np.random.default_rng(3)
rows = []
for ax, scale, label in ((axes[0], "lr", "Left–right position (main test)\n(change, 0–4 scale)"),
                         (axes[1], "imm", "Immigration position (further outcome)\n(change, 0–4 scale)")):
    positions = party_positions(speeches, scale)
    changes = (positions[True] - positions[False]).unstack("party")
    series = [("All established parties", pooled_changes(positions)["common"], ps.ESTABLISHED, TOP)]
    series += [(ps.NAME[p], changes[p], ps.PARTY[p], FIRST_PARTY + i) for i, p in enumerate(FIVE)]
    for name, values, colour, y in series:
        values = values.dropna()
        mean, low, high, n = t_interval(values)
        ax.scatter(values, y + rng.uniform(-0.12, 0.12, len(values)), s=12, color=colour, alpha=0.35, lw=0, zorder=2)
        ax.errorbar(mean, y, xerr=[[mean - low], [high - mean]], fmt="D", color=colour, ms=6, mec="white", lw=1.8, capsize=3, zorder=3)
        rows.append({"scale": scale, "row": name, "change": round(mean, 3), "low": round(low, 3), "high": round(high, 3), "parliaments": n})
    ax.axhline((TOP + FIRST_PARTY) / 2, color="0.6", lw=0.8)
    ax.axvline(0, color="0.35", lw=0.8, zorder=1)
    ax.grid(False)
    ax.set_xlabel(label)
axes[0].set_yticks([TOP] + [FIRST_PARTY + i for i in range(len(FIVE))], ["All established\nparties"] + [ps.NAME[p] for p in FIVE])
axes[0].set_ylim(FIRST_PARTY + len(FIVE) - 1 + 0.46, TOP - 0.54)
ps.save(f, "ch4-h2-positions", OUT / "figures")

text = pd.DataFrame(rows).to_string(index=False)
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig16_positions.txt").write_text(text + "\n")

"""Figure 46 (Appendix H.2) and the numbers of Sections 4.3.3 and H.2: distance between the established parties before
and after entry.

State parliaments, all quarters before entry against all quarters after it up to 2026 (entry quarter left out). Per
parliament and period: mean absolute distance between any two established parties (Freie Wähler included) with at least
20 placed speeches in each period. Change after minus before; one dot per parliament, mean with 95 percent t interval.
"""
import itertools
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from common import SCALES, t_interval
from config import DB, ESTABLISHED, OUT


def mean_pairwise_distance(positions):
    positions = positions.dropna()
    if len(positions) < 2:
        return np.nan
    return np.mean([abs(a - b) for a, b in itertools.combinations(positions, 2)])


con = sqlite3.connect(DB)
speeches = pd.read_sql("SELECT state, event_quarter, party, lr, lr_ok, imm, imm_pos_ok FROM speech "
                       "WHERE chamber = 'landtag' AND event_quarter IS NOT NULL AND event_quarter <> 0", con)
speeches = speeches[speeches.party.isin(ESTABLISHED)].assign(after=lambda d: d.event_quarter > 0)

changes = {}
for scale, flag in SCALES.items():
    cells = speeches[speeches[flag] == 1].groupby(["state", "after", "party"])[scale].agg(["mean", "size"])
    positions = cells[cells["size"] >= 20]["mean"].unstack("after").dropna()
    distance = positions.groupby("state").agg(mean_pairwise_distance)
    changes[scale] = distance[True] - distance[False]

f, ax = ps.figure(height=2.8)
rng = np.random.default_rng(1)
report = []
for i, (scale, label, colour) in enumerate((("lr", "Left–right", ps.PURPLE), ("imm", "Immigration", ps.ORANGE))):
    values = changes[scale].dropna()
    mean, low, high, n = t_interval(values)
    ax.scatter(i + rng.uniform(-0.13, 0.13, len(values)), values, s=22, color=colour, alpha=0.55, edgecolor="white", lw=0.6)
    ax.errorbar(i + 0.28, mean, yerr=[[mean - low], [high - mean]], fmt="D", color=colour, ms=5, lw=1.6, capsize=2.5)
    ax.text(i + 0.35, mean, f"{mean:+.2f}".replace("-", "−"), va="center", fontsize=8, zorder=5,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
    report.append(f"{label}: {mean:+.3f} [{low:+.3f}, {high:+.3f}], {n} parliaments, smaller in {(values < 0).sum()}, larger in {(values > 0).sum()}")
ax.axhline(0, color="0.35", lw=0.8)
ax.set_xticks([0, 1], ["Left–right", "Immigration"])
ax.set_xlim(-0.4, 1.65)
ax.grid(axis="x", visible=False)
ax.set_ylabel("Change in the mean distance between\nthe parties, after minus before (0–4)")
ps.save(f, "ch4-h2-distance", OUT / "figures")

text = "\n".join(report)
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig46_distance.txt").write_text(text + "\n")

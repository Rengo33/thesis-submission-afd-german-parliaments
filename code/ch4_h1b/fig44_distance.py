"""Figure 44 (app-h1b-distance): hostile tone and left-right distance between the speaking and the named party.

Section 4.2.2 (ideological distance), Appendix H.1 and Chapter 5: expected 46 against observed 65 percent hostile
mentions of the AfD. State parliaments, quarters with the AfD seated. A party's position is the mean left-right score of
its speeches with a clear position, per parliament. One point per pair of speaking and named party: hostile share and
distance, first per parliament with at least 30 mentions, then the mean over parliaments. The line is fitted on the
pairs of established parties and extended to the AfD's distances.
"""
import sqlite3

import numpy as np
import pandas as pd

import common as c
import style as ps

FIVE = ["CDU", "SPD", "GRUENE", "LINKE", "FDP"]
LABEL_OFFSET = {"SPD": (-7, -3, "right"), "GRUENE": (0, 7, "center"), "LINKE": (0, -14, "center"),
                "CDU": (-7, -3, "right"), "FDP": (7, -3, "left")}

con = sqlite3.connect(c.DB)
speech = pd.read_sql("SELECT state, party, lr FROM speech WHERE chamber = 'landtag' AND lr_ok = 1 AND afd_seated = 1", con)
position = speech.groupby(["state", "party"]).lr.mean()
pair = pd.read_sql("SELECT state, party, target, hostile FROM pair WHERE chamber = 'landtag' AND afd_seated = 1", con)
pair = pair[pair.party.isin(FIVE) & pair.target.isin(FIVE + ["AfD"]) & (pair.party != pair.target)]
z = pair.groupby(["state", "party", "target"]).hostile.agg(["mean", "size"]).query("size >= 30").reset_index()
z["distance"] = [abs(position.get((s, a), np.nan) - position.get((s, b), np.nan)) for s, a, b in zip(z.state, z.party, z.target)]
z["hostile"] = 100 * z["mean"]
z = z.dropna().groupby(["party", "target"])[["distance", "hostile"]].mean().reset_index()
est = z[z.target != "AfD"]
afd = z[z.target == "AfD"]
slope, intercept = np.polyfit(est.distance, est.hostile, 1)

f, ax = ps.figure(height=3.5)
x = np.array([0, est.distance.max()])
ax.plot(x, slope * x + intercept, color="0.4", lw=1.3, label="Fitted line (established parties)")
x = np.array([est.distance.max(), z.distance.max()])
ax.plot(x, slope * x + intercept, color="0.4", lw=1.3, ls=":", label="Extrapolated")
for party in FIVE + ["AfD"]:
    q = z[z.target == party]
    ax.scatter(q.distance, q.hostile, s=55 if party == "AfD" else 34, color=ps.PARTY[party], edgecolor="white", lw=1, zorder=3,
               label=f"Named party: {ps.NAME[party]}")
for _, r in afd.iterrows():
    dx, dy, ha = LABEL_OFFSET[r.party]
    ax.annotate(ps.NAME[r.party], (r.distance, r.hostile), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8)
ax.set_xlabel("Left–right distance between speaking and named party (0–4)")
ax.set_ylabel("Hostile mentions (%)")
ax.set_ylim(0, 88)
ax.legend(loc="center left", bbox_to_anchor=(1, 0.5))
ps.save(f, "app-h1b-distance", c.FIGURES)

expected = slope * afd.distance + intercept
lines = [f"AfD observed {afd.hostile.mean():.1f}, expected {expected.mean():.1f}",
         f"slope {slope:.1f}, intercept {intercept:.1f}, established pairs {len(est)}, largest distance among them {est.distance.max():.2f}",
         "AfD by speaking party: " + ", ".join(f"{p} distance {d:.2f} observed {h:.1f} expected {e:.1f}"
                                               for p, d, h, e in zip(afd.party, afd.distance, afd.hostile, expected))]
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig44_distance.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

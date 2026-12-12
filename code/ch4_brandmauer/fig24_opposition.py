"""Figure 24 (Section 4.3.2): hostile mentions by parties in opposition of other opposition parties, governing parties
and the AfD, 2014-2026.

Speakers of the five established parties while in opposition, all quarters with the AfD seated. (a) State parliaments:
mean over parliaments with at least 20 mentions per group, 95 percent t interval. (b) Federal parliament: pooled over
mentions, normal interval.
"""
import numpy as np
import pandas as pd
from scipy import stats

from common import FIVE, binomial_half, connect, ps, write_table
from config import ESTABLISHED, OUT

GROUPS = (("other", "0.7", "Other opposition parties"), ("government", "0.3", "Governing parties"), ("afd", ps.PARTY["AfD"], "AfD"))

con = connect()
mentions = pd.read_sql("SELECT chamber, state, party, target, target_in_gov, hostile FROM pair WHERE afd_seated = 1 AND in_gov = 0", con)
mentions = mentions[mentions.party.isin(FIVE) & mentions.target.isin(ESTABLISHED + ["AfD"])]
mentions["group"] = np.where(mentions.target == "AfD", "afd", np.where(mentions.target_in_gov == 1, "government", "other"))

f, axes = ps.figure(height=2.6, ncols=2, sharey=True)
tables = []
for ax, chamber, title in zip(axes, ("landtag", "bundestag"), ("(a) State parliaments", "(b) Federal parliament")):
    own = mentions[mentions.chamber == chamber]
    if chamber == "landtag":
        cells = own.groupby(["party", "state", "group"]).hostile.agg(["mean", "size"])
        by_state = cells[cells["size"] >= 20]["mean"] * 100
        z = by_state.groupby(["party", "group"]).agg(["mean", "std", "size"])
        z["half"] = stats.t.ppf(0.975, (z["size"] - 1).clip(lower=1)) * z["std"] / np.sqrt(z["size"])
    else:
        z = own.groupby(["party", "group"]).hostile.agg(["mean", "size"])
        z = z[z["size"] >= 20]
        z["half"] = binomial_half(z["mean"], z["size"])
        z["mean"] *= 100
    for j, (group, colour, label) in enumerate(GROUPS):
        mean = z["mean"].unstack().reindex(FIVE)[group]
        half = z["half"].unstack().reindex(FIVE)[group]
        ax.barh(np.arange(5) + (j - 1) * 0.26, mean, 0.24, color=colour, label=label, xerr=half, error_kw=dict(lw=0.7, ecolor="0.15"))
    tables.append(f"{title}\n{z.round(1).to_string()}")
    ax.set_title(title)
    ax.set_yticks(range(5), [ps.NAME[p] for p in FIVE])
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Hostile mentions (%)")
axes[0].invert_yaxis()
axes[1].text(2, 1, "never in opposition\nwhile the AfD sat", fontsize=7, color="0.4", va="center")
ps.legend_above(f, ncol=3, handles=axes[0].get_legend_handles_labels()[0])
ps.save(f, "ch4-fur-opposition", OUT / "figures")
write_table("fig24_opposition", "\n\n".join(tables))

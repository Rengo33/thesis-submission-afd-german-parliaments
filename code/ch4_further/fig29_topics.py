"""Figure 29 (Section 4.4.2) and the numbers of its section: hostile mentions of the AfD by topic and speaker party.

Mentions of the AfD by the established parties in the state parliaments, all quarters with the AfD seated, the ten most
frequent topics; a cell needs at least 50 mentions. Also: in how many parliaments immigration is the most hostile topic
(all sixteen topics, at least 20 mentions per parliament and topic), the same table for the federal parliament, and the
change in hostile mentions among the established parties in immigration debates against all other debates (all quarters
after against all quarters before entry, per parliament).
"""
import numpy as np
import pandas as pd
from scipy import stats

from common import connect, ps, write_table
from config import ESTABLISHED, OUT

con = connect()
pairs = pd.read_sql("SELECT chamber, state, event_quarter, afd_seated, party, target, topic, hostile FROM pair", con)
pairs = pairs[pairs.party.isin(ESTABLISHED)]
state = pairs[pairs.chamber == "landtag"]
afd = state[(state.target == "AfD") & (state.afd_seated == 1)]
top = afd.topic.value_counts().index[:10].tolist()


def by_topic_and_party(mentions, topics, minimum):
    cells = mentions[mentions.topic.isin(topics)].groupby(["topic", "party"]).hostile.agg(["mean", "size"])
    return (cells["mean"] * 100).where(cells["size"] >= minimum).unstack().reindex(columns=ESTABLISHED).loc[topics]


table = by_topic_and_party(afd, top, 50)
f, ax = ps.figure(height=3.4)
ax.imshow(table.values, cmap="Greys", vmin=30, vmax=95, aspect="auto")
for i in range(table.shape[0]):
    for j in range(table.shape[1]):
        value = table.values[i, j]
        if np.isnan(value):
            ax.text(j, i, "–", ha="center", va="center", fontsize=8, color="0.5")
        else:
            ax.text(j, i, f"{value:.0f}", ha="center", va="center", fontsize=8, color="white" if value > 70 else "0.1")
ax.set_xticks(range(len(ESTABLISHED)), [ps.NAME[p] for p in ESTABLISHED])
ax.xaxis.tick_top()
ax.tick_params(length=0)
ax.set_yticks(range(len(top)), [topic.replace("_", ", ").capitalize() for topic in top])
ax.grid(False)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_xlabel("Hostile mentions of the AfD (%) by topic and speaker party (–: fewer than 50 mentions)")
ps.save(f, "ch4-fur-topics", OUT / "figures")

cells = afd.groupby(["state", "topic"]).hostile.agg(["mean", "size"])
per_parliament = cells[cells["size"] >= 20]["mean"].unstack()
per_parliament = per_parliament[per_parliament.immigration.notna()]
first = per_parliament.idxmax(axis=1)
rank = per_parliament.rank(axis=1, ascending=False).immigration

federal = pairs[(pairs.chamber == "bundestag") & (pairs.target == "AfD") & (pairs.afd_seated == 1)]
federal_topics = federal.groupby("topic").hostile.agg(["mean", "size"])
federal_table = by_topic_and_party(federal, federal_topics.index.tolist(), 50)

among = state[state.target.isin(ESTABLISHED) & state.event_quarter.notna() & (state.event_quarter != 0)]
among = among.assign(immigration=among.topic == "immigration", after=among.event_quarter > 0)
means = among.groupby(["immigration", "state", "after"]).hostile.mean().unstack() * 100
change = means[True] - means[False]
difference = (change[True] - change[False]).dropna()
test = stats.ttest_1samp(difference, 0)
interval = test.confidence_interval()

lines = [
    "State parliaments, hostile mentions of the AfD (%), mean over the speaker parties of each row:",
    table.mean(axis=1).round(1).to_string(),
    "",
    f"Immigration is the most hostile topic in {(first == 'immigration').sum()} of {len(first)} parliaments, among the three most hostile in {(rank <= 3).sum()}; others first: {first[first != 'immigration'].value_counts().to_dict()}",
    "",
    "Federal parliament, hostile mentions of the AfD by topic (%), pooled and mean over the speaker parties (cells of 50+):",
    pd.DataFrame({"pooled": federal_topics["mean"] * 100, "mentions": federal_topics["size"], "mean over parties": federal_table.mean(axis=1)}).sort_values("pooled", ascending=False).round(1).to_string(),
    "",
    "Hostile mentions among the established parties, all quarters after minus all before entry, mean over parliaments (points):",
    f"  immigration debates {change[True].mean():+.1f}, other debates {change[False].mean():+.1f}",
    f"  difference {difference.mean():+.1f} [{interval.low:+.1f}, {interval.high:+.1f}], p {test.pvalue:.4f}, {len(difference)} parliaments",
    "",
    table.round(1).to_string(),
]
write_table("fig29_topics", "\n".join(lines))

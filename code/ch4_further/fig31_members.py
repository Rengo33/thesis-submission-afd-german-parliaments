"""Figure 31 (Section 4.4.4) and the numbers of its paragraph: individual members.

Members of the five established parties in the state parliaments with at least ten speeches naming an established party
before entry, and at least ten naming the AfD and ten naming an established party while the AfD is seated after entry.
Members are split into four equal groups by their share of hostile mentions of the established parties before entry.
Per group: mean over parliaments (with at least two members of the group) of the share of speeches naming the AfD that
criticise it or are hostile towards it, and of the share naming an established party that are hostile towards it; t
interval across parliaments. Slopes: per parliament (at least eight members), regression on the pre-entry share, both
measured as deviations from the member's party in the same parliament; t interval across parliaments.
"""
import numpy as np
import pandas as pd

from common import FIVE, connect, ps, t_interval, write_table
from config import OUT

MINIMUM = 10
GROUPS = ["Least\ncombative", "2", "3", "Most\ncombative"]

con = connect()
speeches = pd.read_sql("SELECT sid, state, speaker, party, event_quarter, afd_seated FROM speech "
                       "WHERE chamber = 'landtag' AND speaker IS NOT NULL", con)
speeches = speeches[speeches.party.isin(FIVE)].assign(
    before=lambda d: d.event_quarter < 0, after=lambda d: (d.event_quarter >= 1) & (d.afd_seated == 1))
pairs = pd.read_sql("SELECT sid, target, crit, hostile FROM pair WHERE chamber = 'landtag'", con)
named = {"established": pairs[pairs.target.isin(FIVE)].groupby("sid")[["hostile", "crit"]].max(),
         "afd": pairs[pairs.target == "AfD"].groupby("sid")[["hostile", "crit"]].max()}


def member_shares(period, target):
    """Per member: number of speeches naming the target in the period, share hostile, share criticising."""
    own = speeches[speeches[period]].join(named[target], on="sid", how="inner")
    return own.groupby(["state", "speaker"]).agg(party=("party", "first"), n=("hostile", "size"),
                                                 hostile=("hostile", "mean"), crit=("crit", "mean"))


before = member_shares("before", "established")
afd = member_shares("after", "afd")
established = member_shares("after", "established")
members = pd.DataFrame({"party": before.party, "pre_n": before.n, "pre_h": before.hostile})
members = members.join(afd[["n", "hostile", "crit"]].rename(columns={"n": "afd_n", "hostile": "afd_h", "crit": "afd_c"}), how="inner")
members = members.join(established[["n", "hostile"]].rename(columns={"n": "est_n", "hostile": "est_h"}), how="inner")
members = members[(members.pre_n >= MINIMUM) & (members.afd_n >= MINIMUM) & (members.est_n >= MINIMUM)].reset_index()
for column in ("pre_h", "afd_h", "est_h", "afd_c"):
    members[column + "_w"] = members[column] - members.groupby(["state", "party"])[column].transform("mean")
members["diff_w"] = members.est_h_w - members.afd_h_w
members["group"] = pd.qcut(members.pre_h.rank(method="first"), 4, labels=False)


def group_means(column):
    rows = []
    for group, own in members.groupby("group"):
        cells = own.groupby("state")[column].agg(["mean", "size"])
        mean, half, n = t_interval(cells[cells["size"] >= 2]["mean"] * 100)
        rows.append(dict(mean=mean, half=half, parliaments=n, members=len(own), before=own.pre_h.mean() * 100))
    return pd.DataFrame(rows)


def slope(column):
    slopes = [np.polyfit(own.pre_h_w, own[column], 1)[0] for state, own in members.groupby("state")
              if len(own) >= 8 and own.pre_h_w.var() > 0]
    mean, half, n = t_interval(slopes)
    return f"{mean:+.3f} [{mean - half:+.3f}, {mean + half:+.3f}], {n} parliaments"


series = {column: group_means(column) for column in ("afd_c", "afd_h", "est_h")}
f, ax = ps.figure(height=2.6, width=0.75 * ps.WIDTH)
x = np.arange(4)
for column, label, colour, style, marker in (("afd_c", "AfD, criticised", ps.PARTY["AfD"], "-", "o"),
                                             ("afd_h", "AfD, hostile", ps.PARTY["AfD"], ":", "o"),
                                             ("est_h", "Established parties, hostile", ps.ESTABLISHED, ":", "s")):
    ax.errorbar(x, series[column]["mean"].round(1), yerr=series[column]["half"].round(1), color=colour, ls=style, marker=marker,
                ms=4.5, lw=1.4, capsize=2.5, elinewidth=1, label=label, zorder=3)
ax.set_xticks(x, [f"{name}\n({share:.0f}%)" for name, share in zip(GROUPS, series["est_h"].before.round(1))])
ax.set_xlabel("Members by hostile tone towards established parties before entry")
ax.set_ylabel("Mentions after entry (%)")
ax.set_ylim(20, 100)
ax.set_xlim(-0.4, 3.4)
ps.legend_above(ax, ncol=3, fontsize=8)
ps.save(f, "ch4-fur-members", OUT / "figures")

lines = [f"{len(members)} members in {members.state.nunique()} parliaments; by party {members.party.value_counts().to_dict()}"]
for column, label in (("afd_c", "AfD criticised"), ("afd_h", "AfD hostile"), ("est_h", "established parties hostile")):
    lines.append(f"\n{label}, by group (least to most combative):\n" + series[column].round(1).to_string(index=False))
lines.append("\nSlopes within party and parliament (per unit of the pre-entry share):")
for column, label in (("afd_c_w", "AfD criticised"), ("afd_h_w", "AfD hostile"), ("est_h_w", "established parties hostile"),
                      ("diff_w", "established hostile minus AfD hostile")):
    lines.append(f"  {label}: {slope(column)}")
write_table("fig31_members", "\n".join(lines))

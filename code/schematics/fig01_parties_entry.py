"""Figure 1 (Section 2.1): (a) the parties on the left-right scale; (b) the AfD's entry into the state parliaments.

(a) Mean expert placement on the general left-right scale of the Chapel Hill Expert Survey 2019 (Bakker et al. 2020),
0 = extreme left to 10 = extreme right (spec/ches2019_germany.csv, variable lrgen of CHES2019V3.csv). The two dividing
lines lie midway between the neighbouring camps (after Bantel 2023). (b) Cumulative number of state parliaments with an
AfD group, by election year (spec/afd_entries.csv).
"""
import csv
from collections import defaultdict

from matplotlib.patches import Patch

from common import FIGURES, ps
from config import SPEC

# party, side of the axis for its label, horizontal shift of the label
LAYOUT = {"LINKE": ("up", 0), "GRUENE": ("up", -.25), "SPD": ("down", .25), "CDU": ("up", -.2), "FDP": ("down", 0),
          "CSU": ("up", .2), "AfD": ("up", 0)}

with open(SPEC / "ches2019_germany.csv", encoding="utf-8") as fh:
    experts = [(r["party"], r["label"], round(float(r["lrgen"]), 1)) for r in csv.DictReader(fh)]
shown = {party: v for party, _, v in experts}
print("CHES 2019 left-right placement:", shown)
left_right_divide = (shown["SPD"] + shown["CDU"]) / 2
radical_right_divide = (shown["CSU"] + shown["AfD"]) / 2

f, (a, b) = ps.figure(height=4.6, nrows=2, gridspec_kw={"height_ratios": [1, 1.5]})

# (a) the scale
a.set_xlim(-.6, 10.6)
a.set_ylim(-1.9, 1.95)
a.axis("off")
a.annotate("", (10.3, 0), (0, 0), arrowprops=dict(arrowstyle="-|>", color="black", lw=.9, mutation_scale=9, shrinkA=0, shrinkB=0))
for v in range(11):
    a.plot([v, v], [-.07, .07], color="black", lw=.9)
for v, label in ((0, "extreme left"), (5, "centre"), (10, "extreme right")):
    a.text(v, -1.05, f"{v}\n{label}", ha="center", va="top", fontsize=8, linespacing=1.2)
for v in (1, 2, 3, 4, 6, 7, 8, 9):
    a.text(v, -1.05, f"{v}", ha="center", va="top", fontsize=8)
a.plot([left_right_divide, left_right_divide], [-.5, 1.0], color="black", lw=2.2)
a.plot([radical_right_divide, radical_right_divide], [-.5, 1.0], color=ps.GREY, lw=1.5)
a.text(left_right_divide, 1.5, "left–right divide", ha="center", va="bottom", fontsize=8, style="italic")
a.text(radical_right_divide + .1, 1.5, "radical-right divide", ha="left", va="bottom", fontsize=8, style="italic", color=ps.GREY)
for x, camp in ((2.4, "left camp"), (6.6, "right camp"), (9.4, "radical right")):
    a.text(x, 1.12, camp, ha="center", va="bottom", fontsize=8, color="0.35")
for party, label, v in experts:
    side, dx = LAYOUT[party]
    afd = party == "AfD"
    y = .58 if side == "up" else -.58
    a.annotate(f"{label}\n{v:.1f}", (v, 0), (v + dx, y), ha="center", va="center", fontsize=8, linespacing=1.1, color="white" if afd else "black",
               bbox=dict(boxstyle="round,pad=0.25", fc=ps.PARTY["AfD"] if afd else "white", ec="0.3", lw=.6),
               arrowprops=dict(arrowstyle="-", color="0.3", lw=.6, shrinkA=0, shrinkB=2.5))
    a.plot([v], [0], "o", ms=4.5, mfc=ps.PARTY[party] if afd else "white", mec="black", mew=.9, zorder=3)
ps.panel(a, "a", "Parties in Germany on the left–right scale of the Chapel Hill Expert Survey, 2019")

# (b) entries by election year
entered = defaultdict(list)
with open(SPEC / "afd_entries.csv", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        if r["parliament"] != "BT":
            entered[int(r["election_date"][:4])].append(r["parliament"])
years = sorted(entered)
earlier = 0
for year in years:
    n = len(entered[year])
    b.bar(year, earlier, width=.6, color=ps.LIGHT, lw=0)
    b.bar(year, n, bottom=earlier, width=.6, color=ps.BLUE, lw=0)
    earlier += n
    b.text(year, earlier + .4, ", ".join(entered[year]), ha="center", va="bottom", fontsize=8)
b.annotate("Federal parliament: September 2017", (2016.68, 12.6), (2016.0, 16.6), fontsize=8, ha="center", va="center",
           arrowprops=dict(arrowstyle="-|>", color="0.3", lw=.7, mutation_scale=8))
b.set_ylim(0, 19.5)
b.set_yticks(range(0, 17, 4))
b.set_xticks(years)
b.set_ylabel("State parliaments with AfD")
b.legend(handles=[Patch(color=ps.BLUE, label="Entered in this year"), Patch(color=ps.LIGHT, label="Entered in an earlier year")], loc="upper left")
ps.panel(b, "b", "Entry of the AfD into the sixteen state parliaments, by election year")
ps.save(f, "two-faces-parties-entry", FIGURES)

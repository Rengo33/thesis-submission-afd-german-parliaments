"""Figure 9 (Section 4.1): criticism and left-right positions around the AfD's entry, by quarter since entry.

State parliaments, speeches up to March 2020 (the corpus that covers every entry), quarters -8 to 8, entry quarter left
out. Each series is the mean over parliaments with at least 20 speeches in the quarter, with a 95 percent t interval.
(a) Speeches of the established parties that criticise another established party (of those naming one, and of all) and
that criticise the AfD (of those naming it, and of all). (b) Mean left-right position of speeches with a clear position.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from matplotlib.lines import Line2D
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from config import DB, ESTABLISHED, OUT

QUARTER_LABEL = "Quarters since the AfD's first sitting (entry quarter left out)"
LIGHT_BLUE = "#8fb8de"   # criticism of the AfD among all speeches


def by_quarter(speeches, column):
    """Mean over parliaments with 20+ speeches per quarter and the half width of its 95 percent t interval."""
    cells = speeches.groupby(["state", "event_quarter"])[column].agg(["mean", "size"])
    by_state = cells[cells["size"] >= 20]["mean"].unstack()
    n = by_state.notna().sum()
    half = stats.t.ppf(0.975, (n - 1).clip(lower=1)) * by_state.std() / n ** 0.5
    return pd.DataFrame({"mean": by_state.mean(), "half": half, "parliaments": n})


def draw_series(ax, series, colour):
    """One series, broken at the entry quarter; returns its legend handle."""
    for side in (series.index < 0, series.index > 0):
        part = series[side]
        ax.plot(part.index, part["mean"], color=colour, marker="o")
        ax.fill_between(part.index, part["mean"] - part.half, part["mean"] + part.half, color=colour, alpha=0.13, lw=0)
    return Line2D([], [], color=colour, marker="o")


con = sqlite3.connect(DB)
speeches = pd.read_sql("SELECT sid, state, event_quarter, party, lr, lr_ok FROM speech "
                       "WHERE chamber = 'landtag' AND corpus = 'v5_3' AND event_quarter BETWEEN -8 AND 8 AND event_quarter <> 0", con)
pairs = pd.read_sql("SELECT sid, party, target, crit FROM pair WHERE chamber = 'landtag'", con)
among = pairs[pairs.party.isin(ESTABLISHED) & pairs.target.isin(ESTABLISHED)]
afd = pairs[pairs.target == "AfD"]
speeches["names_est"] = speeches.sid.isin(among.sid)
speeches["crit_est"] = speeches.sid.isin(among.sid[among.crit == 1]).astype(float) * 100
speeches["names_afd"] = speeches.sid.isin(afd.sid)
speeches["crit_afd"] = speeches.sid.isin(afd.sid[afd.crit == 1]).astype(float) * 100
est = speeches[speeches.party.isin(ESTABLISHED)]
after = est[est.event_quarter > 0]
placed = speeches[speeches.lr_ok == 1]

criticism = [
    ("Criticism of another established party", ps.ESTABLISHED, by_quarter(est[est.names_est], "crit_est")),
    ("Criticism of the AfD", ps.PARTY["AfD"], by_quarter(after[after.names_afd], "crit_afd")),
    ("Criticism of another established party", ps.GREY, by_quarter(est, "crit_est")),
    ("Criticism of the AfD", LIGHT_BLUE, by_quarter(after, "crit_afd")),
]
positions = [
    ("Established parties", ps.ESTABLISHED, by_quarter(placed[placed.party.isin(ESTABLISHED)], "lr")),
    ("AfD", ps.PARTY["AfD"], by_quarter(placed[placed.party == "AfD"], "lr")),
]
keys = ["est_named", "afd_named", "est_all", "afd_all", "lr_established", "lr_afd"]
table = pd.concat({k: s for k, (_, _, s) in zip(keys, criticism + positions)}, names=["series", "quarter"]).round(2)

f = ps.plt.figure(figsize=(ps.WIDTH, 3.8))
grid = f.add_gridspec(2, 2, width_ratios=[1.35, 1], height_ratios=[0.62, 2.75])
legend_a, legend_b = f.add_subplot(grid[0, 0]), f.add_subplot(grid[0, 1])
a, b = f.add_subplot(grid[1, 0]), f.add_subplot(grid[1, 1])
blank = Line2D([], [], lw=0)
handles = [blank]
labels = ["Of the speeches that name the party:"]
for i, (label, colour, series) in enumerate(criticism):
    if i == 2:
        handles.append(blank)
        labels.append("Of all speeches:")
    handles.append(draw_series(a, series, colour))
    labels.append(label)
ps.entry_line(a)
a.set_ylim(0, 100)
a.set_xlim(-8.4, 8.4)
a.set_xticks(range(-8, 9, 2))
a.set_xlabel(QUARTER_LABEL)
a.set_ylabel("Speeches criticising (%)")
handles_b = [draw_series(b, series, colour) for _, colour, series in positions]
ps.entry_line(b)
b.set_ylim(0, 4)
b.set_xlim(-8.4, 8.4)
b.set_xticks(range(-8, 9, 2))
b.set_xlabel("Quarters since the AfD's first sitting")
b.set_ylabel("Left–right position (0 left, 4 right)")
for ax, letter, title, h, l in ((legend_a, "a", "Criticism (H1a, H1b)", handles, labels),
                                (legend_b, "b", "Left–right position (H2)", handles_b, [p[0] for p in positions])):
    ax.axis("off")
    ps.panel(ax, letter, title)
    legend = ax.legend(h, l, loc="upper left", bbox_to_anchor=(0, 1), ncol=1, borderaxespad=0, handlelength=2, labelspacing=0.25)
    for text in legend.get_texts():
        if text.get_text().endswith(":"):
            text.set_fontweight("bold")
ps.save(f, "ch4-overview", OUT / "figures")

text = table.unstack("series").to_string()
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig09_overview.txt").write_text(text + "\n")

"""Figure 41 (fig:h1a-sensitivity, results-h1a-sensitivity), Appendix F.2: how large a departure from parallel trends
the H1a first-year estimate can bear (Rambachan and Roth 2023).

The event-study estimates of quarters -12 to -2 and 1 to 4 (reference -1; no control and electoral calendar, common.py)
and their delete-one-parliament jackknife covariance go to fig41_honest.R (R package HonestDiD), which returns the 95
percent intervals of the mean of quarters 1 to 4. (a) Departure as a share of the largest change between two quarters
before entry; (b) change of the trend per quarter.

Writes out/tables/fig41_sensitivity.txt.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
import common as m
from common import CONTROLS, OUT, STATES

QUARTERS = list(range(-12, -1)) + [1, 2, 3, 4]
PANELS = {"rm": [0, .25, .5, .75, 1.0], "sd": [0, .1, .2, .3, .5, 1.0]}


def estimates(xs, states):
    c = m.run(xs, states)[0]
    return np.array([c[k] for k in QUARTERS])


with tempfile.TemporaryDirectory() as folder:
    for name in ("none", "calendar"):
        xs = CONTROLS[name]
        reps = np.array([estimates(xs, [s for s in STATES if s != d]) for d in STATES])
        centred = reps - reps.mean(0)
        V = (len(reps) - 1) / len(reps) * centred.T @ centred
        pd.Series(estimates(xs, STATES)).to_csv(Path(folder) / f"b_{name}.csv", index=False)
        pd.DataFrame(V).to_csv(Path(folder) / f"V_{name}.csv", index=False)
    subprocess.run(["Rscript", str(Path(__file__).with_name("fig41_honest.R")), folder], check=True)
    H = pd.read_csv(Path(folder) / "honest.csv")
    for control in ("none", "calendar"):
        for kind, levels in (("original", [0]), ("rm", PANELS["rm"][1:]), ("sd", PANELS["sd"])):
            values = sorted(H.loc[(H.control == control) & (H.kind == kind), "M"])
            if values != levels:
                raise ValueError(f"Unexpected sensitivity grid for {control}, {kind}: {values}")

lines = ["95% intervals of the H1a first-year estimate under departures from parallel trends (HonestDiD)",
         "kind: original = parallel trends; rm = relative magnitude Mbar; sd = smoothness M (pp per quarter)", ""]
lines += [f"   {r.control:9s} {r.kind:9s} {r.M:5.2f}  {r.lb:+7.2f} to {r.ub:+7.2f}" for r in H.itertuples()]
print("\n".join(lines))
m.write("fig41_sensitivity.txt", lines)


def interval(control, kind, M):
    if kind == "rm" and M == 0:
        kind = "original"
    r = H[(H.control == control) & (H.kind == kind) & np.isclose(H.M, M)].iloc[0]
    return r.lb, r.ub


f, axes = ps.figure(height=2.9, ncols=2, sharey=True)
for ax, letter, title, kind, label in (
        (axes[0], "a", "Departure relative to the changes before entry", "rm",
         "Allowed departure, as a share of the largest\nchange between two quarters before entry"),
        (axes[1], "b", "Change of the trend", "sd", "Allowed change of the trend per quarter\n(percentage points)")):
    ps.zero_line(ax)
    for control, dx, colour in (("none", -.12, "black"), ("calendar", .12, ps.GREY)):
        for i, M in enumerate(PANELS[kind]):
            ax.plot([i + dx] * 2, interval(control, kind, M), color=colour, lw=3, solid_capstyle="butt")
    ax.set_xticks(range(len(PANELS[kind])))
    ax.set_xticklabels([f"{M:.2f}" if kind == "rm" else f"{M:.1f}" for M in PANELS[kind]])
    ax.set_xlabel(label)
    ps.panel(ax, letter, title)
axes[0].set_ylabel("95% interval of the first-year\neffect (percentage points)")
ps.legend_above(f, ncol=2, handles=[Line2D([], [], color="black", lw=3, label="No control"),
                                    Line2D([], [], color=ps.GREY, lw=3, label="Electoral calendar as control")])
ps.save(f, "results-h1a-sensitivity", OUT / "figures")

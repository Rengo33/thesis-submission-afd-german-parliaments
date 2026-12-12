"""Figures 42 and 43 (Appendix F.4) and the difference-in-differences numbers of Sections 4.2.3 and F.4: event study of
H2 by quarter, relative to the parliaments the AfD had not yet entered.

Outcomes, cells of parliament x party x calendar quarter, established parties as speakers, state parliament speeches up
to March 2020, entry quarter left out:
  M  mean left-right position of the speeches with a clear position;
  D  each party's absolute distance to the mean position of the other parties in the same parliament and quarter (cells
     with at least five placed speeches, at least two parties; each cell counts once).
Estimate for parliament s, entry quarter g and event quarter k: per party, (Y[g+k] - Y[g-1]) minus the mean of the same
change over the party cells of parliaments not yet entered in either quarter (at least two); mean over the parties of s
weighted by the speeches in quarter g+k; then mean over parliaments. Bavaria and Hesse, entered last, only compare.
Standard errors: delete-one-parliament jackknife; intervals with t (13 df).
Panel (b) takes the electoral calendar out of the outcome first: dummies for each of the four quarters before a new
parliament first sits, its first quarter and the four quarters after, fitted with unit and quarter effects on the
quarters before entry (the year before entry left out).
Text: first year (quarters 1 to 4) against quarter -1 and against the year before entry; joint test of the leads -8 to
-2 (Hotelling form with the jackknife covariance); mean of all quarters before entry.
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
from config import DB, ESTABLISHED, OUT, SPEC

QUARTERS = [k for k in range(-12, 9) if k not in (0, -1)]     # -1 is the reference quarter
T13 = stats.t.ppf(0.975, 13)
CALENDAR = ["c-4", "c-3", "c-2", "c-1", "start", "after"]
SUMMARY = {"first year": range(1, 5), "all quarters before": range(-12, -1)}


def load_cells():
    """M and D cells with their speech weights, entry quarter G per parliament and the calendar dummies."""
    con = sqlite3.connect(DB)
    speeches = pd.read_sql("SELECT state, party, year, quarter, event_quarter, lr, lr_ok FROM speech "
                           "WHERE chamber = 'landtag' AND corpus = 'v5_3' AND event_quarter <> 0", con)
    speeches = speeches[speeches.party.isin(ESTABLISHED)]
    speeches["qi"] = speeches.year * 4 + speeches.quarter - 1
    entry = (speeches.qi - speeches.event_quarter).groupby(speeches.state).first().astype(int).to_dict()
    m = speeches[speeches.lr_ok == 1].groupby(["state", "party", "qi"]).lr.agg(["mean", "size"]).reset_index()
    m = m.rename(columns={"mean": "y", "size": "n"})
    d = m[m.n >= 5].copy()
    group = d.groupby(["state", "qi"]).y
    d["count"] = group.transform("size")
    d = d[d["count"] >= 2]
    d["y"] = (d.y - (group.transform("sum") - d.y) / (d["count"] - 1)).abs()
    d = d.drop(columns="count").assign(n=1)
    terms = {s["state"]: s["terms"] for s in json.loads((SPEC / "state_timeline_2008_2019.json").read_text())["states"]}
    starts = {s: [first_sitting_quarter(t) for t in ts] for s, ts in terms.items()}
    assert all(entry[s] in starts[s] for s in entry), "entry quarter is not the start of a term"
    return {"M": calendar(m, entry, starts), "D": calendar(d, entry, starts)}, entry


def first_sitting_quarter(term):
    day = pd.Timestamp(term["first_sitting"]) if term["first_sitting"] else pd.Timestamp(term["election"]) + pd.Timedelta(days=30)
    return 4 * day.year + day.quarter - 1


def calendar(cells, entry, starts):
    cells = cells.copy()
    for k in (-4, -3, -2, -1):
        cells[f"c{k}"] = [float(any(q - e == k for e in starts[s])) for s, q in zip(cells.state, cells.qi)]
    cells["start"] = [float(q in starts[s]) for s, q in zip(cells.state, cells.qi)]
    cells["after"] = [float(any(1 <= q - e <= 4 for e in starts[s])) for s, q in zip(cells.state, cells.qi)]
    cells["k"] = cells.qi - cells.state.map(entry)
    cells["unit"] = cells.state + "|" + cells.party
    return cells[cells.k != 0]


def adjusted(cells, states, controls):
    """Cells of `states`, with the calendar effects taken out of y if controls are given."""
    cells = cells[cells.state.isin(states)]
    if not controls:
        return cells
    fit = cells[(cells.k < 0) & ~cells.k.between(-4, -1)]
    x = np.column_stack([pd.get_dummies(fit.unit).values.astype(float), pd.get_dummies(fit.qi).values.astype(float)[:, 1:], fit[controls].values])
    w = np.sqrt(fit.n.values.astype(float))
    b = np.linalg.lstsq(x * w[:, None], fit.y.values * w, rcond=None)[0][-len(controls):]
    return cells.assign(y=cells.y - cells[controls].values @ b)


class Panel:
    """Outcome and weight by unit (parliament|party) and calendar quarter."""

    def __init__(self, cells, entry):
        self.y = cells.pivot(index="unit", columns="qi", values="y")
        self.n = cells.pivot(index="unit", columns="qi", values="n")
        self.state = {u: u.split("|")[0] for u in self.y.index}
        self.entry = entry

    def value(self, unit, q):
        return self.y.at[unit, q] if q in self.y.columns else np.nan

    def effect(self, s, states, q, base):
        """Speech-weighted mean over the units of s of their change from `base` to quarter q minus the mean change of the
        units of parliaments not yet entered by q (base: a quarter index or a function of the unit)."""
        change = (lambda u: self.value(u, q) - base(u)) if callable(base) else (lambda u: self.value(u, q) - self.value(u, base))
        last = max(q, base) if not callable(base) else max(q, self.entry[s])
        controls = [change(u) for u in self.y.index if self.state[u] != s and self.state[u] in states and self.entry[self.state[u]] > last]
        controls = [c for c in controls if c == c]
        if len(controls) < 2:
            return np.nan
        num = den = 0.0
        for u in self.y.index:
            if self.state[u] != s:
                continue
            d = change(u)
            if d == d:
                num += self.n.at[u, q] * (d - np.mean(controls))
                den += self.n.at[u, q]
        return num / den if den > 0 else np.nan


def by_quarter(cells, entry, states):
    """Mean over parliaments of the estimate for each event quarter, plus the summary means of SUMMARY."""
    panel = Panel(cells, entry)
    est = pd.DataFrame({s: {k: panel.effect(s, states, entry[s] + k, entry[s] - 1) for k in QUARTERS} for s in states}).T
    mean = est.mean()
    summary = pd.Series({name: mean.reindex(list(ks)).mean() for name, ks in SUMMARY.items()})
    return pd.concat([mean, summary]), est


def year_before(cells, entry, states):
    """First year against the mean of the year before entry (at least two of its quarters)."""
    panel = Panel(cells, entry)
    per_state = []
    for s in states:
        quarters = [entry[s] + j for j in range(-4, 0)]

        def base(u):
            values = [v for v in (panel.value(u, q) for q in quarters) if v == v]
            return np.mean(values) if len(values) >= 2 else np.nan
        values = [v for v in (panel.effect(s, states, entry[s] + k, base) for k in range(1, 5)) if v == v]
        if len(values) >= 2:
            per_state.append(np.mean(values))
    return np.mean(per_state)


def jackknife(estimate, states):
    full = estimate(states)
    replicates = [estimate([s for s in states if s != dropped]) for dropped in states]
    stacked = pd.DataFrame(replicates) if isinstance(full, pd.Series) else np.array(replicates)
    n = len(states)
    se = np.sqrt((n - 1) / n * ((stacked - stacked.mean()) ** 2).sum())
    return full, se, stacked


def joint_test(full, replicates, leads, n_states):
    r = replicates[leads].values
    m = len(r)
    v = (m - 1) / m * (r - r.mean(0)).T @ (r - r.mean(0))
    b = full[leads].values.astype(float)
    wald = float(b @ np.linalg.pinv(v) @ b)
    q = len(leads)
    f_stat = (n_states - q) / (q * (n_states - 1)) * wald
    return f_stat, stats.f.sf(f_stat, q, n_states - q)


outcomes, entry = load_cells()
states = sorted(entry)
report = []
results = {}
for outcome, cells in outcomes.items():
    for control, columns in (("none", []), ("calendar", CALENDAR)):
        full, se, replicates = jackknife(lambda st: by_quarter(adjusted(cells, st, columns), entry, st)[0], states)
        results[outcome, control] = (full, se)
        n_quarter = by_quarter(adjusted(cells, states, columns), entry, states)[1].notna().sum()
        report.append(f"== {outcome}, control: {control}")
        report.append(pd.DataFrame({"estimate": full[QUARTERS], "se": se[QUARTERS], "parliaments": n_quarter}).round(3).T.to_string())
        for name in SUMMARY:
            report.append(f"   {name:24s} {full[name]:+.3f} (SE {se[name]:.3f}) [{full[name] - T13 * se[name]:+.3f}, {full[name] + T13 * se[name]:+.3f}]")
        if control == "none":
            leads = list(range(-8, -1))
            est = by_quarter(cells, entry, states)[1]
            f_stat, p = joint_test(full, replicates, leads, int(est[leads].notna().all(axis=1).sum()))
            report.append(f"   joint test of the leads -8..-2: F {f_stat:.2f}, p {p:.3f}")
            year, year_se, _ = jackknife(lambda st: year_before(cells, entry, st), states)
            report.append(f"   first year against the year before entry {year:+.3f} (SE {year_se:.3f})")

for outcome, name in (("M", "results-h2-eventstudy-m"), ("D", "results-h2-eventstudy-d")):
    f, axes = ps.figure(height=2.7, ncols=2, sharey=True)
    for ax, control, letter, title in zip(axes, ("none", "calendar"), "ab", ("No control", "Electoral calendar as control")):
        full, se = results[outcome, control]
        ps.zero_line(ax)
        ps.entry_line(ax)
        ax.errorbar(QUARTERS, full[QUARTERS], yerr=T13 * se[QUARTERS], fmt="o", color="black", ecolor="0.45", elinewidth=1.0)
        ax.plot([-1], [0], "o", mfc="white", mec="black", mew=1.0)
        ps.panel(ax, letter, title)
        ax.set_xticks(range(-12, 9, 4))
        ax.set_xlabel("Quarters since the AfD's first sitting")
        ax.set_ylim(-0.4, 0.4)
        ax.set_yticks([-0.4, -0.2, 0, 0.2, 0.4])
    axes[0].set_ylabel("Difference in scale points (0–4)")
    ps.legend_above(f, ncol=3, handles=[Line2D([], [], marker="o", color="black", ls="", label="Estimate"),
                                        Line2D([], [], color="0.45", lw=1.0, label="95% confidence interval"),
                                        Line2D([], [], marker="o", mfc="white", mec="black", ls="", label="Reference quarter (−1)")])
    ps.save(f, name, OUT / "figures")

text = "\n".join(report)
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "fig42_43_event_study.txt").write_text(text + "\n")

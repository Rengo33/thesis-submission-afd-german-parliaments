"""Quarter panel and event-study estimator of the H1a part of Appendix F (Figures 40 and 41, Tables 27 to 29).

Panel: per state parliament and quarter, the share of the naming speeches of the established parties that criticise
another established party (the H1a outcome of ch4_h1a/common.py), quarters with at least 30 naming speeches.

Estimator (Callaway and Sant'Anna 2021, not-yet-entered comparison parliaments, universal reference quarter): for a
parliament entered in quarter g and an event quarter k,
    (Y[s, g+k] - Y[s, g-1]) minus the mean of (Y[c, g+k] - Y[c, g-1]) over the parliaments c not yet entered in either
quarter (at least two), averaged over parliaments. Standard errors: delete-one-parliament jackknife, t with 13 degrees
of freedom (fourteen parliaments with comparison parliaments, minus one).

Controls are taken out of the outcome first: Y - b'X, with b from a regression of Y on parliament and quarter effects
and X on the quarters before entry, refitted in every jackknife replicate.
  economy   unemployment rate and real GDP growth against the same quarter a year earlier
  calendar  the electoral calendar: one dummy for each of the four quarters before a new parliament first sits, one for
            the quarter in which it does, one for the four quarters after; fitted at elections without AfD entry (the
            four quarters before entry are left out of the fit)
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

_spec = importlib.util.spec_from_file_location("h1a", Path(__file__).resolve().parents[1] / "ch4_h1a" / "common.py")
h1a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(h1a)

from config import DATA, EAST, ESTABLISHED, OUT  # noqa: E402  (config is on the path once h1a is loaded)

G = h1a.G
STATES = h1a.STATES
DF = 13
T975 = stats.t.ppf(.975, DF)
KS = [k for k in range(-12, 9) if k != 0]          # event quarters; the entry quarter is left out
ECONOMY = ["unemployment", "gdp_growth"]
CALENDAR = ["c-4", "c-3", "c-2", "c-1", "start", "after"]
CONTROLS = {"none": [], "economy": ECONOMY, "calendar": CALENDAR}


def quarter_panel():
    cells = []
    for s in STATES:
        x = h1a.flags(h1a.MP[s], ESTABLISHED)
        g = x.groupby("q").agg(hits=("crit", "sum"), n=("name", "sum"))
        g = g[g.n >= h1a.MIN_CELL]
        cells.append(pd.DataFrame({"state": s, "qi": g.index, "y": 100 * g.hits / g.n, "n": g.n, "g": G[s]}))
    return pd.concat(cells, ignore_index=True)


P = quarter_panel()
covariates = pd.read_csv(DATA / "h1a" / "covariates.csv")
covariates["qi"] = 4 * covariates.year + covariates.quarter - 1
P = P.merge(covariates[["state", "qi"] + ECONOMY], how="left")
TERMQ = {s: [h1a.term_quarter(t) for t in h1a.TIMELINE[s]["terms"]] for s in STATES}
assert all(G[s] in TERMQ[s] for s in STATES)       # every entry quarter is the start of a term
for k in (-4, -3, -2, -1):
    P[f"c{k}"] = [float(any(q - e == k for e in TERMQ[s])) for s, q in zip(P.state, P.qi)]
P["start"] = [float(q in TERMQ[s]) for s, q in zip(P.state, P.qi)]
P["after"] = [float(any(1 <= q - e <= 4 for e in TERMQ[s])) for s, q in zip(P.state, P.qi)]
P["entry_campaign"] = [1 <= G[s] - q <= 4 for s, q in zip(P.state, P.qi)]


def adjusted(states, xs):
    """Parliaments x quarters panel of the outcome with the controls xs taken out, and their coefficients."""
    Q = P[P.state.isin(states)]
    if not xs:
        return Q.pivot(index="state", columns="qi", values="y"), {}
    fit = Q[Q.qi < Q.g].dropna(subset=xs)
    if any(x in CALENDAR for x in xs):
        fit = fit[~fit.entry_campaign]                # the calendar is fitted on elections without AfD entry
    X = np.column_stack([pd.get_dummies(fit.state).values.astype(float),
                         pd.get_dummies(fit.qi).values.astype(float)[:, 1:], fit[xs].values])
    b = np.linalg.lstsq(X, fit.y.values, rcond=None)[0][-len(xs):]
    Y = Q.assign(y=Q.y - Q[xs].values @ b).pivot(index="state", columns="qi", values="y")
    return Y, dict(zip(xs, b))


def value(Y, s, t):
    return Y.at[s, t] if t in Y.columns else np.nan


def study(Y, states, base=-1):
    """Parliaments x event quarters: change against the base quarter minus the change in the parliaments not yet entered."""
    out = {}
    for s in states:
        b = G[s] + base
        if np.isnan(value(Y, s, b)):
            continue
        for k in KS:
            t = G[s] + k
            if k == base or np.isnan(value(Y, s, t)):
                continue
            controls = [value(Y, c, t) - value(Y, c, b) for c in states if c != s and G[c] > max(t, b)]
            controls = [x for x in controls if not np.isnan(x)]
            if len(controls) >= 2:
                out[(s, k)] = value(Y, s, t) - value(Y, s, b) - np.mean(controls)
    return pd.Series(out).unstack().reindex(columns=[k for k in KS if k != base])


SUMMARIES = {"first year (1..4)": range(1, 5), "second year (5..8)": range(5, 9), "quarters -4..-2": range(-4, -1),
             "year -2 (-8..-5)": range(-8, -4), "year -3 (-12..-9)": range(-12, -8), "all quarters before (-12..-2)": range(-12, -1)}


def summarise(E):
    """Mean coefficient by event quarter (over parliaments), plus the means over the periods of SUMMARIES."""
    c = E.mean()
    return pd.concat([c, pd.Series({k: c.reindex(list(ks)).mean() for k, ks in SUMMARIES.items()})])


def run(xs, states=STATES):
    Y, b = adjusted(states, xs)
    E = study(Y, states)
    return summarise(E), E, b


def jackknife_se(reps):
    reps = np.asarray(reps, dtype=float)
    n = len(reps)
    return np.sqrt((n - 1) / n * ((reps - reps.mean(0)) ** 2).sum(0))


def jack(xs):
    """Event study with controls xs: estimates, jackknife SE, the parliaments x quarters table, the coefficients."""
    full, E, b = run(xs)
    reps = pd.DataFrame([run(xs, [s for s in STATES if s != d])[0] for d in STATES])
    return full, pd.Series(jackknife_se(reps.values), index=reps.columns), E, b


def year_test(Y, states, ref):
    """First year against a reference of several quarters (three or more with data), comparison = parliaments entered
    later; one value per parliament with two or more quarters of the first year."""
    def base(s, quarters):
        x = [value(Y, s, q) for q in quarters]
        x = [a for a in x if not np.isnan(a)]
        return np.mean(x) if len(x) >= 3 else np.nan

    out = {}
    for s in states:
        g = G[s]
        ref_quarters = [g + j for j in range(ref[0], ref[1] + 1)]
        own = base(s, ref_quarters)
        if np.isnan(own):
            continue
        diffs = []
        for k in range(1, 5):
            t = g + k
            if np.isnan(value(Y, s, t)):
                continue
            controls = [value(Y, c, t) - base(c, ref_quarters) for c in states if c != s and G[c] > max(t, g)]
            controls = [a for a in controls if not np.isnan(a)]
            if len(controls) >= 2:
                diffs.append(value(Y, s, t) - own - np.mean(controls))
        if len(diffs) >= 2:
            out[s] = np.mean(diffs)
    return pd.Series(out, dtype=float)


def p_two_sided(estimate, se):
    return 2 * stats.t.sf(abs(estimate / se), DF)


def write(name, lines):
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    (OUT / "tables" / name).write_text("\n".join(lines) + "\n")

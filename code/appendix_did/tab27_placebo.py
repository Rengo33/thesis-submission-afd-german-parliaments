"""Table 28 (tab:h1a-placebo), Appendix F.2: the first year after elections with and without AfD entry.

The comparison of common.py at the entry elections and at the sixteen elections before entry at which the AfD did not
enter (Table 13 pool), no control. Also report all available earlier elections as a sensitivity check. Reference: the last quarter before the first sitting, or the year before
it (three or more quarters with data). Comparison parliaments: not yet entered by the AfD; in the second version also
without a new parliament of their own within four quarters. Delete-one-parliament jackknife, t with 13 df, two-sided p.

Writes out/tables/tab27_placebo.txt.
"""
import numpy as np
import pandas as pd

import common as m
from common import G, STATES, TERMQ, jackknife_se, p_two_sided, value

Y0 = m.adjusted(STATES, [])[0]
ENTRY = [(s, G[s]) for s in STATES]
OTHER = [(s, m.h1a.term_quarter(t)) for s, t in m.h1a.ORDINARY]
BROAD = [(s, e) for s in STATES for e in TERMQ[s] if Y0.columns.min() < e < G[s]]     # first sittings without AfD entry
FIRST_YEAR = [1, 2, 3, 4]


def comparable(c, s, t, e, strict):
    """c can serve as comparison for the election (s, e) in quarter t."""
    if c == s or G[c] <= t:
        return False
    return not (strict and any(abs(x - e) <= 4 for x in TERMQ[c]))


def by_quarter(states, events, strict):
    """Reference quarter -1: mean over elections, for each quarter of the first year, then over the four quarters."""
    Y = Y0.loc[states]
    out = {}
    for s, e in events:
        if s not in states or np.isnan(value(Y, s, e - 1)):
            continue
        for k in FIRST_YEAR:
            t = e + k
            if np.isnan(value(Y, s, t)):
                continue
            controls = [value(Y, c, t) - value(Y, c, e - 1) for c in states if comparable(c, s, max(t, e - 1), e, strict)]
            controls = [x for x in controls if not np.isnan(x)]
            if len(controls) >= 2:
                out[(s, e, k)] = value(Y, s, t) - value(Y, s, e - 1) - np.mean(controls)
    means = pd.Series(out, dtype=float).groupby(level=2).mean()
    if set(means.index) != set(FIRST_YEAR):
        raise ValueError("Missing post-election quarter")
    return means.mean(), len({(s, e) for s, e, k in out})


def by_year(states, events, strict):
    """Reference year -4..-1: one value per election, mean over elections."""
    Y = Y0.loc[states]

    def base(s, e):
        x = [value(Y, s, e + j) for j in range(-4, 0)]
        x = [a for a in x if not np.isnan(a)]
        return np.mean(x) if len(x) >= 3 else np.nan

    out = {}
    for s, e in events:
        if s not in states or np.isnan(base(s, e)):
            continue
        diffs = []
        for k in FIRST_YEAR:
            t = e + k
            if np.isnan(value(Y, s, t)):
                continue
            controls = [value(Y, c, t) - base(c, e) for c in states if comparable(c, s, t, e, strict)]
            controls = [a for a in controls if not np.isnan(a)]
            if len(controls) >= 2:
                diffs.append(value(Y, s, t) - base(s, e) - np.mean(controls))
        if len(diffs) >= 2:
            out[(s, e)] = np.mean(diffs)
    return pd.Series(out, dtype=float).mean(), len(out)


def row(estimator, strict, pool):
    def three(states):
        entry, n_entry = estimator(states, ENTRY, strict)
        other, n_other = estimator(states, pool, strict)
        return np.array([entry, other, entry - other]), n_entry, n_other

    full, n_entry, n_other = three(STATES)
    se = jackknife_se([three([s for s in STATES if s != d])[0] for d in STATES])
    return full, se, n_entry, n_other


lines = ["First year after elections with and without AfD entry (pp, jackknife SE), no control",
         "N counts distinct elections contributing at least one contrast to the estimate."]
for name, pool in (("Table 13 election pool", OTHER), ("Sensitivity: all available earlier elections", BROAD)):
    lines.extend(["", f"{name} ({len(pool)} candidates without AfD entry)",
                  f"{'Comparison parliaments':36s}{'AfD entry':>14s}{'No AfD entry':>14s}{'Difference':>14s}"
                  f"{'p':>8s}  N entry / other"])
    for reference, estimator in (("last quarter", by_quarter), ("year", by_year)):
        lines.append(f"Reference: {reference} before the first sitting")
        for label, strict in (("Not yet entered", False), ("Not yet entered, no own election", True)):
            full, se, n_entry, n_other = row(estimator, strict, pool)
            cells = "".join(f"{e:+7.1f} ({s:.1f})" for e, s in zip(full, se))
            lines.append(f"   {label:33s}{cells}{p_two_sided(full[2], se[2]):8.3f}  {n_entry:2d} / {n_other:2d}")
print("\n".join(lines))
m.write("tab27_placebo.txt", lines)

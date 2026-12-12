"""Table 29 (tab:h1a-timing), Appendix F.2: the quarter of AfD entry and state characteristics, 2010 to 2013, and the
estimates of the text that follows it by group of parliaments.

Spearman rank correlations, sixteen states, between the entry quarter and: the mean level of criticism (the quarter
panel of common.py), its linear trend in points per year, an eastern state, the mean unemployment rate, the mean real
GDP growth. Text: the first-year difference with the year before entry as the reference (common.year_test, at least two
comparison parliaments in every quarter), for all parliaments, eastern and western ones (Berlin western) and without
the entries of 2017.

Writes out/tables/tab28_timing.txt.
"""
import numpy as np
import pandas as pd
from scipy import stats

import common as m
from common import EAST, G, P, STATES, covariates

early = P[(P.qi >= 4 * 2010) & (P.qi < 4 * 2014)]
period = covariates[covariates.year.between(2010, 2013)].groupby("state")
characteristics = {
    "Level of criticism": early.groupby("state").y.mean(),
    "Trend in criticism": early.groupby("state").apply(lambda z: np.polyfit(z.qi / 4, z.y, 1)[0]),
    "Eastern state": pd.Series({s: float(s in EAST) for s in STATES}),
    "Unemployment rate": period.unemployment.mean(),
    "GDP growth": period.gdp_growth.mean(),
}
entry = pd.Series(G).reindex(STATES)
lines = ["Entry quarter and state characteristics, 2010 to 2013: Spearman's rho, sixteen states",
         f"{'':24s}{'rho':>8s}{'p':>8s}"]
for label, x in characteristics.items():
    rho, p = stats.spearmanr(entry, x.reindex(STATES), nan_policy="omit")
    lines.append(f"{label:24s}{rho:+8.2f}{p:8.2f}")

by_parliament = m.year_test(m.adjusted(STATES, [])[0], STATES, (-4, -1))
west = set(STATES) - EAST
not_2017 = {s for s in STATES if G[s] // 4 != 2017}
lines.append("")
lines.append("First year against the year before entry, no control (pp)")
for label, group in (("all parliaments", STATES), ("eastern", EAST), ("western, Berlin included", west), ("without the entries of 2017", not_2017)):
    x = by_parliament[[s for s in by_parliament.index if s in group]]
    lines.append(f"   {label:30s}{x.mean():+6.1f}  ({len(x)} parliaments)")
print("\n".join(lines))
m.write("tab28_timing.txt", lines)

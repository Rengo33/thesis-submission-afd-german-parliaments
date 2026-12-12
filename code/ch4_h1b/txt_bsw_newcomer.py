"""Section 4.2.2 (parliamentary novelty) and Chapter 5: hostile tone towards the BSW against the AfD.

Descriptive gaps among mentions by established parties, with at least 20 mentions of each target
in the same state and year. Repeated years within three states do not give seven independent states.
Writes out/tables/txt_bsw_newcomer.txt.
"""
import sqlite3

import pandas as pd

import common as c

con = sqlite3.connect(c.DB)
p = pd.read_sql("SELECT state, year, party, target, hostile FROM pair WHERE chamber = 'landtag' AND target IN ('AfD', 'BSW')", con)
p = p[p.party.isin(c.ESTABLISHED)]
g = p.groupby(["state", "year", "target"]).hostile.agg(["mean", "size"])
share = (g[g["size"] >= c.MIN_MENTIONS]["mean"].unstack().dropna() * 100)
gap = share.BSW - share.AfD
by_state = gap.groupby(level="state").mean()
lines = [
    f"Hostile tone among mentions by established parties (at least {c.MIN_MENTIONS} mentions per target and parliament-year)",
    f"AfD {share.AfD.mean():.1f}%, BSW {share.BSW.mean():.1f}%, mean BSW minus AfD {gap.mean():+.1f} pp",
    f"BSW lower in {(gap < 0).sum()} of {len(gap)} parliament-years across {len(by_state)} states.",
    share.assign(gap_pp=gap).round(1).reset_index().to_string(index=False),
    "Mean gap by state (pp)", by_state.round(1).to_string(),
    f"Equal weight per state: {by_state.mean():+.1f} pp. Descriptive comparison only.",
]
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "txt_bsw_newcomer.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

"""Section 4.4.3: interjections of the CDU/CSU during AfD speeches, by the role of the reacting party.

All quarters with the AfD seated. Rate per 10,000 words of AfD speakers, per parliament and role of the reacting party
(governing or opposition), cells with at least 10,000 words, as in Figure 30.
- Within the same parliament and role, the SPD, the Greens and Die Linke minus the CDU/CSU (8.3, 4.4, 7.5).
- In the parliaments where the CDU/CSU sat both in government and in opposition, government minus opposition.
- Federal parliament: CDU/CSU rate while governing and while in opposition, pooled over speeches.
Writes out/tables/txt_cdu_heckles_by_role.txt.
"""
from scipy import stats

import common as c


def interval(d):
    d = d.dropna()
    lo, hi = stats.t.interval(0.95, len(d) - 1, d.mean(), stats.sem(d))
    return f"{d.mean():+.1f} [{lo:+.1f}, {hi:+.1f}], n {len(d)}, p {stats.ttest_1samp(d, 0).pvalue:.3f}"


x = c.reactions()
x = x[(x.afd_seated == 1) & (x.party == "AfD") & x.source.isin(c.FIVE)]
state = c.rate(x[x.chamber == "landtag"], ["source", "sg"], "int", min_words=10000).unstack("source")
lines = [f"state parliaments, same parliament and role, {p} minus CDU/CSU: {interval(state[p] - state['CDU'])}"
         for p in ("SPD", "GRUENE", "LINKE")]
cdu = state["CDU"].unstack("sg")
lines.append(f"state parliaments, CDU/CSU governing minus opposition, same parliament: {interval(cdu[True] - cdu[False])}")
federal = x[(x.chamber == "bundestag") & (x.source == "CDU")].groupby("sg")[["int", "w"]].sum()
for governs, row in federal.iterrows():
    lines.append(f"federal parliament, CDU/CSU {'governing' if governs else 'in opposition'}: {1e4 * row['int'] / row.w:.1f}")
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "txt_cdu_heckles_by_role.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

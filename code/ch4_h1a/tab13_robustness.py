"""Table 13 (tab:h1a-robustness) and the numbers of the text of Section 4.2.1 on the main H1a comparison.

The share of naming speeches that criticise another established party, year before against year after entry, in each
of the sixteen parliaments, against the sixteen ordinary elections of 2009 to 2013 (Welch difference). Rows of Table 13:
main result, parties seated in both years, one speaking party left out, the same members in both years (members with
five or more naming speeches in each year; mean over members, then over parliaments), with government members, the
four larger parties only. Text: the levels (80 and 73 percent), how often the parties name one another, and the share
of all their speeches that criticise another established party.

Writes out/tables/tab13_robustness.txt.
"""
import numpy as np
import pandas as pd
from scipy import stats

import common as h
from common import ALL, BEFORE, AFTER, ESTABLISHED, FOUR, G, MP, OUT, STATES, fmt, mean_ci, welch

lines = []


def out(text=""):
    print(text)
    lines.append(text)


def compare(label, entry, ordinary):
    out(f"{label:32s} entry {fmt(mean_ci(entry))} | ordinary {fmt(mean_ci(ordinary))} | difference {fmt(welch(entry, ordinary))}")


def levels(src):
    table = pd.DataFrame({s: [h.year(h.flags(src[s], ESTABLISHED), G[s], w) for w in (BEFORE, AFTER)] for s in STATES}).T
    return f"{table[0].mean():.1f} -> {table[1].mean():.1f}"


out("H1a: year after minus year before entry, percentage points; t intervals over parliaments; difference to the")
out(f"ordinary elections: Welch. Ordinary elections: {len(h.ORDINARY)} in {len({s for s, _ in h.ORDINARY})} parliaments.")
out()
out(f"criticise | name, level before -> after: {levels(MP)}")
main = h.at_entry()
ordinary_main = h.at_ordinary()
compare("Main result", main, ordinary_main)

# Preserve the original election weights, deleting each state from both groups together.
delta = main.mean() - ordinary_main.mean()
rep = np.array([main.drop(s).mean() - ordinary_main[ordinary_main.index.get_level_values(0) != s].mean()
                for s in STATES])
df = len(rep) - 1
se = np.sqrt(df / len(rep) * np.sum((rep - rep.mean())**2))
half = stats.t.ppf(.975, df) * se
out(f"   State jackknife: {delta:+.2f} [{delta - half:+.2f}, {delta + half:+.2f}], "
    f"SE {se:.2f}, t({df}), p {2 * stats.t.sf(abs(delta / se), df):.4f}")
out("   per parliament: " + " ".join(f"{h.NAME[s]} {v:+.1f}" for s, v in main.sort_values().items()))
compare("name another established party", h.at_entry(y="name"), h.at_ordinary(y="name"))
compare("share of all speeches criticising", h.at_entry(y="crit"), h.at_ordinary(y="crit"))
out()
out("Which parties are counted")
compare("Parties seated in both years", h.at_entry(parties="seated"), h.at_ordinary(parties="seated"))
for party in ESTABLISHED:          # left out as a speaker, still counted as a target
    def without(s):
        x = h.flags(MP[s], ESTABLISHED)
        x = x[x.party != party]
        return h.year(x, G[s], AFTER) - h.year(x, G[s], BEFORE)
    out(f"   without {party:6s} as a speaker   entry {fmt(mean_ci([without(s) for s in STATES]))}")
out()
out("Which people are counted")


def same_members(s, e, k=5):
    """Mean change of the members with k or more naming speeches in both years (3 or more such members)."""
    x = h.flags(MP[s], ESTABLISHED)
    x = x[x.name & x.speaker.notna()]
    x = x.assign(member=x.party + "|" + x.speaker.astype("Int64").astype(str))
    before = x[(x.q - e).between(*BEFORE)].groupby("member").crit.agg(["mean", "size"])
    after = x[(x.q - e).between(*AFTER)].groupby("member").crit.agg(["mean", "size"])
    both = before.join(after, lsuffix="0", rsuffix="1", how="inner")
    both = both[(both.size0 >= k) & (both.size1 >= k)]
    return (100 * (both.mean1 - both.mean0).mean() if len(both) >= 3 else np.nan), len(both)


entry = {s: same_members(s, G[s]) for s in STATES}
ordinary = {(s, t["election"]): same_members(s, h.term_quarter(t)) for s, t in h.ORDINARY}
compare("Same members in both years", pd.Series({k: v[0] for k, v in entry.items()}), pd.Series({k: v[0] for k, v in ordinary.items()}))
out(f"   members: {sum(v[1] for v in entry.values())} at entry, {sum(v[1] for v in ordinary.values())} at ordinary elections")
out(f"With government members, level: {levels(ALL)}")
compare("With government members", h.at_entry(src=ALL), h.at_ordinary(src=ALL))
out()
out("Narrower group")
compare("Four larger parties only", h.at_entry(parties=FOUR), h.at_ordinary(parties=FOUR))

(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "tab13_robustness.txt").write_text("\n".join(lines) + "\n")

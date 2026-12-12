"""Section 4.2.1 and Chapter 5: applause and interjections across the line between government and opposition at entry.

Interjections decline by 2.7 per 10,000 words more than after ordinary elections, not significant; speeches that do not
mention the AfD also draw more applause from the other side. State parliaments, reactions of a governing party to an
opposition speaker and the reverse, without the AfD. Per parliament: rate in the four quarters before and the four
after the event quarter (at least three quarters and 20,000 words on each side). Change at the AfD's first sitting
against the change at the earlier ordinary elections (Welch interval). Writes out/tables/txt_h1a_reactions.txt.
"""
import pandas as pd
from scipy import stats

import common as c

x = c.reactions()
entry = c.first_sitting_quarters(x)
ordinary = c.ordinary_elections(entry)
x = x[(x.chamber == "landtag") & (x.rel == "across")]


def window(d, y, state, event):
    """Rate in the year before and the year after the event quarter; None with fewer than three quarters or 20,000 words
    on a side (the three quarters, as in Figure 13, leave out the 2009 elections whose year before lies mostly before
    the records start)."""
    z = d[(d.state == state) & (d.q - event).between(-4, 4) & (d.q != event)]
    quarters = z.groupby(z.q > event).q.nunique()
    z = z.groupby(z.q > event)[[y, "w"]].sum()
    if len(z) < 2 or (z.w < 20000).any() or (quarters < 3).any():
        return None
    return list(1e4 * z[y] / z.w)


def change(d, y, events):
    rates = pd.DataFrame({e: r for e in events for r in [window(d, y, *e)] if r}, index=["before", "after"]).T
    return rates, rates.after - rates.before


def interval(v):
    lo, hi = stats.t.interval(0.95, len(v) - 1, v.mean(), stats.sem(v))
    return f"{v.mean():+.1f} [{lo:+.1f}, {hi:+.1f}]"


lines = []
for label, d in (("all speeches", x), ("speeches not naming the AfD", x[x.names_afd == 0])):
    for y, name in (("app", "applause"), ("int", "interjections")):
        e, de = change(d, y, list(entry.items()))
        o, do = change(d, y, ordinary)
        welch = stats.ttest_ind(de, do, equal_var=False)
        ci = welch.confidence_interval()
        lines.append(f"{label}, {name}: entry {e.before.mean():.1f} -> {e.after.mean():.1f}, change {interval(de)}, "
                     f"up in {(de > 0).sum()} of {len(de)} | ordinary {o.before.mean():.1f} -> {o.after.mean():.1f}, "
                     f"change {interval(do)}, n {len(do)} | difference {de.mean() - do.mean():+.1f} "
                     f"[{ci.low:+.1f}, {ci.high:+.1f}], p {welch.pvalue:.3f}")
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "txt_h1a_reactions.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

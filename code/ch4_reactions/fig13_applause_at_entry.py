"""Figure 13 (ch4-h1a-applause): applause across the line between government and opposition, before and after entry.

Section 4.2.1 (applause almost doubles, up in fifteen of sixteen parliaments, barely changes after ordinary elections)
and Chapter 5. State parliaments to March 2020, applause of a governing party during an opposition speech and the
reverse, without the AfD, per 10,000 words and reacting party. Events: the AfD's first sitting in each parliament, and
the first sitting after each earlier election (ordinary elections). (a) Rate by quarter around the event: the level
before the event plus the mean change against it, with 95 percent t intervals of the change. (b) Year after minus year
before (at least three quarters on each side), one dot per parliament, and the difference between the two kinds of
event (Welch interval). The numbers are written to out/tables/fig13_applause_at_entry.txt.
"""
import numpy as np
import pandas as pd
from scipy import stats

import common as c
import style as ps


def tci(m):
    """Mean over events (rows) per quarter (columns) and the half width of its 95 percent t interval."""
    m = m.astype(float)
    n = m.notna().sum()
    return m.mean(), stats.t.ppf(0.975, (n - 1).clip(lower=1)) * m.std() / np.sqrt(n)


def signed(v):
    return f"{v:+.1f}".replace("-", "−")


x = c.reactions()
entry = c.first_sitting_quarters(x)
x = x[(x.chamber == "landtag") & (x.rel == "across") & (x.date < "2020-04-01")]
sums = x.groupby(["state", "q"])[["app", "w"]].sum()


def year_rates(state, event):
    """Rate in the four quarters before and the four after the event quarter; NaN with fewer than three quarters."""
    out = []
    for lo, hi in ((-4, 0), (1, 5)):
        z = sums.loc[state].reindex(range(event + lo, event + hi)).dropna()
        out.append(1e4 * z.app.sum() / z.w.sum() if len(z) >= 3 else np.nan)
    return out


def quarter_rates(state, event):
    z = sums.loc[state].reindex(range(event - 4, event + 5))
    z.index = range(-4, 5)
    return (1e4 * z.app / z.w).drop(0)


events = [
    ("AfD entry", ps.PARTY["AfD"], [(s, q) for s, q in entry.items()]),
    ("Ordinary elections", ps.GREY, c.ordinary_elections(entry)),
]
f, axs = ps.figure(height=3.0, ncols=2, gridspec_kw=dict(width_ratios=[1.25, 1]))
rng = np.random.default_rng(1)
changes = []
lines = []
for i, (label, colour, ev) in enumerate(events):
    v = np.array([year_rates(s, e) for s, e in ev])
    ok = ~np.isnan(v).any(axis=1)
    v = v[ok]
    d = pd.Series(v[:, 1] - v[:, 0])
    changes.append(d)
    m, h = d.mean(), stats.t.ppf(0.975, len(d) - 1) * d.std() / len(d) ** 0.5
    ax = axs[1]
    ax.scatter(i + rng.uniform(-0.13, 0.13, len(d)), d, s=18, color=colour, alpha=0.55, edgecolor="white", lw=0.6)
    ax.errorbar(i + 0.28, m, yerr=h, fmt="D", color=colour, ms=5, lw=1.6, capsize=2.5, mec="white")
    ax.text(i + 0.36, m, f"{signed(m)}\nup in {(d > 0).sum()} of {len(d)}", va="center", fontsize=8, zorder=5,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    q = pd.DataFrame([quarter_rates(s, e) for (s, e), k in zip(ev, ok) if k])
    before = q[[-4, -3, -2, -1]].mean(axis=1)
    dev = q.sub(before, axis=0)
    level = before.mean()
    ax = axs[0]
    for k, side in enumerate((dev[[-4, -3, -2, -1]], dev[[1, 2, 3, 4]])):
        mean, half = tci(side)
        ax.plot(mean.index, level + mean, color=colour, marker="o", label=f"{label} ({len(q)})" if k == 0 else None)
        ax.fill_between(mean.index, level + mean - half, level + mean + half, color=colour, alpha=0.14, lw=0)
    lines.append(f"{label}: year before {v[:, 0].mean():.1f}, year after {v[:, 1].mean():.1f}, change {m:+.1f} "
                 f"[{m - h:+.1f}, {m + h:+.1f}], up in {(d > 0).sum()} of {len(d)}; by quarter "
                 + " ".join(f"{k}:{level + val:.1f}" for k, val in dev.mean().items()))
welch = stats.ttest_ind(changes[0], changes[1], equal_var=False)
ci = welch.confidence_interval()
gap = changes[0].mean() - changes[1].mean()
lines.append(f"difference AfD entry minus ordinary elections {gap:+.1f} [{ci.low:+.1f}, {ci.high:+.1f}], p {welch.pvalue:.4f}")

ax = axs[0]
ps.entry_line(ax)
ax.set_ylim(0)
ax.set_xticks([-4, -3, -2, -1, 1, 2, 3, 4])
ax.set_xlabel("Quarters since the new parliament first sat")
ax.set_ylabel("Applause between government and\nopposition, per 10,000 words and party")
ax.legend(loc="upper left")
ps.panel(ax, "a", "By quarter")
ax = axs[1]
ps.zero_line(ax)
ax.set_xticks([0, 1], ["AfD entry", "Ordinary elections\nbefore the AfD"])
ax.tick_params(axis="x", length=0)
ax.set_xlim(-0.4, 1.95)
ax.set_title(f"(b) Change, one dot per parliament\nDifference: {signed(gap)} [{signed(ci.low)}, {signed(ci.high)}]")
ax.set_ylabel("Year after minus year before")
ax.grid(axis="x", visible=False)
ps.save(f, "ch4-h1a-applause", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig13_applause_at_entry.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

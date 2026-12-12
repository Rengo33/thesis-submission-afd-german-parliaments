"""Figure 20 (ch4-bm-reactions): applause and interjections between government and opposition, 2009-2026.

Section 4.3.1. Reactions of a governing party to an opposition speaker and the reverse, per 10,000 words of the speaker
and per reacting party. (a) State parliaments: rate per parliament and year (at least 20,000 words), mean over
parliaments; the band is the 95 percent t interval of each parliament's deviation from its own mean over the years.
(b) Federal parliament: rate per year; the band is 1.96 bootstrap standard errors over sitting days (200 draws).
The yearly values are written to out/tables/fig20_reactions_by_year.txt.
"""
import numpy as np
import pandas as pd
from scipy import stats

import common as c
import style as ps

SERIES = (("int", ps.ORANGE, "Interjections"), ("app", ps.PURPLE, "Applause"))


def within(m):
    """Mean over parliaments (rows) by year (columns); half width of the interval of the deviations from each row's mean."""
    m = m.astype(float)
    dev = m.sub(m.mean(axis=1), axis=0)
    n = dev.notna().sum()
    return m.mean(), stats.t.ppf(0.975, (n - 1).clip(lower=1)) * dev.std() / np.sqrt(n)


def bootstrap_days(days, y):
    """1.96 standard errors of the yearly rate, resampling sitting days within each year."""
    rng = np.random.default_rng(1)
    out = {}
    for year, g in days.groupby("year"):
        v = g[[y, "w"]].values
        draws = (v[rng.integers(0, len(v), len(v))] for _ in range(200))
        out[year] = 1.96 * np.std([1e4 * z[:, 0].sum() / z[:, 1].sum() for z in draws])
    return pd.Series(out)


x = c.reactions()
x = x[x.rel == "across"]
f, axs = ps.figure(height=2.0, ncols=2, sharey=True)
lines = []
for ax, chamber, letter, title in zip(axs, ("landtag", "bundestag"), "ab", ("State parliaments", "Federal parliament")):
    if chamber == "landtag":
        ax.axvspan(2014, 2019, color=ps.SHADE, lw=0, zorder=0)
        ax.axvspan(2019.75, 2021.5, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
        ax.text(2014.1, 27.5, "AfD enters", fontsize=8, color="0.4", va="top")
        ax.text(2019.8, 27.5, "Pandemic", fontsize=8, color="0.4", va="top")
    else:
        ps.entry_line(ax, 2017.8)
        ax.text(2017.6, 27.5, "AfD enters", fontsize=8, color="0.4", va="top", ha="right")
        ax.axvspan(2020.2, 2021.5, color=ps.SHADE_PANDEMIC, lw=0, zorder=0)
        ax.text(2020.25, 27.5, "Pandemic", fontsize=8, color="0.4", va="top")
        ax.axvspan(2021.9, 2024.85, color=ps.SHADE, lw=0, zorder=0)
        ax.text(2022.05, 0.3, "Traffic-light\ncoalition", fontsize=7, color="0.4", va="bottom", linespacing=0.95)
    d = x[x.chamber == chamber]
    for y, colour, label in SERIES:
        by_year = c.rate(d, ["year"], y).unstack("year")
        if chamber == "landtag":
            m, h = within(by_year)
        else:
            days = d.groupby(["year", "date"])[["app", "int", "w"]].sum().reset_index()
            m, h = by_year.iloc[0], bootstrap_days(days, y)
        ax.plot(m.index, m, color=colour, marker="o", label=label)
        ax.fill_between(m.index, m - h, m + h, color=colour, alpha=0.14, lw=0)
        lines.append(f"{title:18s} {label:9s} " + " ".join(f"{year}:{v:.1f}" for year, v in m.items()))
    ps.panel(ax, letter, title)
    ax.set_ylim(0, 28)
    ax.set_xlim(2008.5, 2026.5)
    ax.set_xticks(range(2010, 2027, 4))
axs[0].set_ylabel("Per 10,000 words\nand reacting party")
ps.legend_above(f, ncol=2, handles=axs[0].get_legend_handles_labels()[0][::-1])
ps.save(f, "ch4-bm-reactions", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig20_reactions_by_year.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

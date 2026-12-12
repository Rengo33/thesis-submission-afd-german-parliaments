"""Figure 40 (fig:h1a-main, results-h1a-main) and Table 27 (tab:h1a-pretrend), Appendix F.2.

The H1a event study by quarter against the last quarter before entry, without control, with the economy and with the
electoral calendar (common.py). Figure 40: (a) no control, (b) electoral calendar. Table 27: the mean differences
before entry by period, the mean difference detectable with 80 percent power ((t_0.975 + t_0.80) x the SE of the mean
over the eleven quarters before entry, t with 13 df) and the first-year difference.

Writes out/tables/fig40_tab26_event_study.txt.
"""
import sys
from pathlib import Path

from matplotlib.lines import Line2D
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps
import common as m
from common import CONTROLS, DF, KS, OUT, T975, p_two_sided

ROWS = [("Quarters -4 to -2", "quarters -4..-2"), ("Second year before entry (quarters -8 to -5)", "year -2 (-8..-5)"),
        ("Third year before entry (quarters -12 to -9)", "year -3 (-12..-9)"),
        ("All eleven quarters before entry", "all quarters before (-12..-2)")]
POWER = stats.t.ppf(.975, DF) + stats.t.ppf(.80, DF)

lines = ["H1a event study by quarter, reference = quarter -1, comparison = parliaments not yet entered",
         "percentage points; delete-one-parliament jackknife SE; t with 13 df", ""]
results = {}
for name, xs in CONTROLS.items():
    full, se, E, b = m.jack(xs)
    results[name] = (full, se, E)
    ks = list(E.columns)
    lines.append(f"== controls: {name}" + ("   coefficients: " + ", ".join(f"{k} {v:+.2f}" for k, v in b.items()) if b else ""))
    lines.append("   quarter     " + " ".join(f"{k:>6d}" for k in ks))
    lines.append("   estimate    " + " ".join(f"{full[k]:+6.2f}" for k in ks))
    lines.append("   SE          " + " ".join(f"{se[k]:6.2f}" for k in ks))
    lines.append("   parliaments " + " ".join(f"{int(E[k].notna().sum()):6d}" for k in ks))
    for k in m.SUMMARIES:
        lines.append(f"   {k:32s} {full[k]:+6.2f}  SE {se[k]:4.2f}  p two-sided {p_two_sided(full[k], se[k]):.3f}")
    lines.append("")

lines.append("Table 27: mean difference (jackknife SE)")
lines.append(f"   {'':48s}" + "".join(f"{name:>16s}" for name in CONTROLS))
for label, key in ROWS:
    lines.append(f"   {label:48s}" + "".join(f"{results[n][0][key]:+8.1f} ({results[n][1][key]:.1f})" for n in CONTROLS))
lines.append(f"   {'Mean difference detectable with 80 percent power':48s}"
             + "".join(f"{POWER * results[n][1]['all quarters before (-12..-2)']:16.1f}" for n in CONTROLS))
lines.append(f"   {'First-year difference':48s}"
             + "".join(f"{results[n][0]['first year (1..4)']:+8.1f} ({results[n][1]['first year (1..4)']:.1f})" for n in CONTROLS))
print("\n".join(lines))
m.write("fig40_tab26_event_study.txt", lines)

legend = [Line2D([], [], marker="o", color="black", ls="", label="Estimate"),
          Line2D([], [], color="0.45", lw=1.0, label="95% confidence interval"),
          Line2D([], [], marker="o", mfc="white", mec="black", ls="", label="Reference quarter (−1)")]
f, axes = ps.figure(height=2.7, ncols=2, sharey=True)
for ax, (name, letter, title) in zip(axes, (("none", "a", "No control"), ("calendar", "b", "Electoral calendar as control"))):
    full, se, _ = results[name]
    ks = [k for k in KS if k != -1]
    ps.zero_line(ax)
    ps.entry_line(ax)
    ax.errorbar(ks, [full[k] for k in ks], yerr=[T975 * se[k] for k in ks], ls="", marker="o", color="black", ecolor="0.45", elinewidth=1.0)
    ax.plot([-1], [0], "o", mfc="white", mec="black", mew=1.0)
    ps.panel(ax, letter, title)
    ax.set_xticks(range(-12, 9, 4))
    ax.set_xlabel("Quarters since the AfD's first sitting")
axes[0].set_ylabel("Difference in percentage points")
ps.legend_above(f, ncol=3, handles=legend)
ps.save(f, "results-h1a-main", OUT / "figures")

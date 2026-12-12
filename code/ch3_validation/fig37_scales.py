"""Figure 37 (fig:validation-scales) and the position numbers of Section 3.4.3: step 3, the left-right position of the
speeches that both the author and Jev place on the scale (Jev: probability of a position at or above config.CUT_LEFT_RIGHT).

Text: how many speeches each places, the correlation, the mean gap, Jev's offset to the right, before and after entry.

Writes out/figures/validation-scales.pdf and out/tables/fig37_scales.txt.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import FIGURES, save, step3_speeches, yes  # noqa: E402
from config import CUT_LEFT_RIGHT  # noqa: E402

s = step3_speeches()
placed_by_author = s.author.classifiable == 1
placed_by_jev = yes(s.jev.classifiable, CUT_LEFT_RIGHT) == 1
both = s[placed_by_author & placed_by_jev]
author, jev = both.author.left_right, both.jev.left_right
offset = jev - author

lines = ["Step 3: left-right position (0 strong left, 4 strong right), 80 speeches",
         f"placed by the author: {placed_by_author.sum()}, by Jev: {placed_by_jev.sum()}, by both: {len(both)}",
         f"correlation {author.corr(jev):.3f}, mean absolute gap {offset.abs().mean():.3f}, "
         f"mean author {author.mean():.3f}, mean Jev {jev.mean():.3f}, Jev minus author {offset.mean():+.3f}"]
for label, period in (("before entry", ~both.after), ("after entry", both.after)):
    lines.append(f"{label}: {period.sum()} speeches, Jev minus author {offset[period].mean():+.3f}")
save("\n".join(lines), "fig37_scales.txt")

jitter = np.random.default_rng(3).uniform(-.14, .14, len(both))
f, ax = ps.figure(height=3.2)
ax.plot([0, 4], [0, 4], color="0.6", lw=1, ls="--", zorder=1)
ax.scatter(author + jitter, jev, s=16, color=ps.PURPLE, alpha=.45, edgecolor="white", lw=.5, zorder=2)
means = jev.groupby(author.values).agg(["mean", "size"])
means = means[means["size"] >= 3]
ax.scatter(means.index, means["mean"], marker="D", s=36, color=ps.ORANGE, edgecolor="white", lw=1.2, zorder=3,
           label="Mean (three cases or more)")
ax.set_title(f"Correlation {author.corr(jev):.2f}, {len(both)} speeches")
ax.set_xlim(-.3, 4.3)
ax.set_ylim(-.3, 4.3)
ax.set_xticks(range(5))
ax.set_yticks(range(5))
ax.set_aspect("equal")
ax.set_xlabel("Author (0 strong left, 4 strong right)")
ax.set_ylabel("Jev (same scale)")
ax.legend(loc="upper left", borderaxespad=.2, handletextpad=.3)
ps.save(f, "validation-scales", FIGURES)

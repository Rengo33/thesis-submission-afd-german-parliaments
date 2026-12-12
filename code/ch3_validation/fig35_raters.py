"""Figure 35 (fig:validation-raters), Appendix D: every coder and model on the 46 speech-party pairs of step 1.

For each coder, author or model: the mean Cohen's kappa with the four authors' blind codes (an author is compared with the
other three) and the share of pairs coded yes. Jev at the cutoffs of Section 3.4 (criticism 0.5, hostile tone 0.45).

Writes out/figures/validation-raters.pdf and out/tables/fig35_raters.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import AUTHORS, CUT, FIGURES, coded, jev_pairs, kappa, pair_rows, read, save, yes  # noqa: E402

TITLES = {"criticism": "Criticism of a party", "hostile": "Hostile tone"}
JEV = "Jev (decision model)"
RANGE = "#eaf1f8"
COLOR = {"author": ps.GREY, "llm": ps.ORANGE, "jev": ps.PURPLE}
LEGEND = {"author": "Human coder (against the other three)", "llm": "Chat LLM", "jev": "Jev, used for the full run"}

codes = coded(pair_rows(read("step1_codes")))
jev = jev_pairs()
tables = {}
for m in TITLES:
    a = codes[m].unstack("coder")
    a[JEV] = yes(jev[m], CUT[m]).reindex(a.index)
    rows = []
    for r in ["Gemini", "ChatGPT", "Claude"] + AUTHORS + [JEV]:   # the three chat LLMs agree exactly on criticism: this order
        k = np.mean([kappa(a[r], a[h]) for h in AUTHORS if h != r])
        kind = "author" if r in AUTHORS else "jev" if r == JEV else "llm"
        name = f"Coder {AUTHORS.index(r) + 1}" if r in AUTHORS else r
        rows.append(dict(name=name, kappa=k, percent_yes=round(100 * a[r].mean()), kind=kind))
    # highest first; at equal rounded values Jev first, then the higher unrounded value
    rows.sort(key=lambda x: (-round(x["kappa"], 2), x["kind"] != "jev", -x["kappa"]))
    tables[m] = pd.DataFrame(rows).round({"kappa": 2})

save("\n\n".join(f"{TITLES[m]}: mean kappa with the four authors, percent of the 46 pairs coded yes\n{t.to_string(index=False)}"
                 for m, t in tables.items()), "fig35_raters.txt")

f, axs = ps.figure(height=3.0, ncols=2)
for ax, (m, t), letter in zip(axs, tables.items(), "ab"):
    authors = t[t.kind == "author"].kappa
    ax.axvspan(authors.min(), authors.max(), color=RANGE, lw=0, zorder=0)
    for i, x in enumerate(t.itertuples()):
        ax.plot([0, x.kappa], [i, i], color="0.88", lw=2.2, zorder=1, solid_capstyle="butt")
        ax.scatter(x.kappa, i, s=46 if x.kind == "jev" else 32, color=COLOR[x.kind], edgecolor="white", lw=1.0, zorder=3)
        ax.text(x.kappa + .03, i, f"{x.kappa:.2f}  ({x.percent_yes}% coded yes)", va="center", fontsize=8, color="0.2")
    ax.set_yticks(range(len(t)), t.name)
    ax.set_ylim(len(t) - .4, -.6)
    for label in ax.get_yticklabels():
        if label.get_text() == JEV:
            label.set_fontweight("bold")
    ax.set_xlim(0, 1.36)
    ax.set_xticks([0, .2, .4, .6, .8, 1])
    ax.spines["bottom"].set_bounds(0, 1)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlabel("Mean Cohen's kappa with the human coders", x=.37)
    ps.panel(ax, letter, TITLES[m])
handles = [Line2D([], [], marker="o", ls="", ms=6, color=COLOR[k], label=LEGEND[k]) for k in COLOR]
ps.legend_above(f, ncol=2, handles=handles + [Patch(color=RANGE, label="Range of the human coders")])
ps.save(f, "validation-raters", FIGURES)

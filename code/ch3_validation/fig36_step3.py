"""Figure 36 (fig:validation-step3) and the numbers of Section 3.4.3 and Appendix D: step 3, Jev against
the authors on 80 new speeches at the cutoffs of config.py.

Figure: F1 score and Cohen's kappa with 95 percent bootstrap intervals (2,000 samples of speeches), and the F1 score of a
rule that always answers yes. Text: the shares of pairs coded yes by the authors and by Jev, hostile tone towards the
AfD against other parties, and the agreement on speeches of 100 to 299 words against longer ones.

Writes out/figures/validation-step3.pdf and out/tables/fig36_step3.txt.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import CUT, FIGURES, MEASURES, save, scores, speeches, step3, step3_results, yes  # noqa: E402

LABELS = MEASURES | {"classifiable": "Speech can be placed\nleft–right"}

result = step3_results()
share = result.yes_reference / result.n
result["f1_always_yes"] = 2 * share / (1 + share)
result["percent_authors"] = 100 * share
result["percent_jev"] = 100 * result.yes_model / result.n

pairs = step3()
pairs = pairs[~pairs.own]
groups = {"target AfD": pairs.index.get_level_values("target") == "AfD",
          "other target": pairs.index.get_level_values("target") != "AfD",
          "100 to 299 words": pairs.words < 300, "300 words or more": pairs.words >= 300}
by_group = []
for m in MEASURES:
    for label, mask in groups.items():
        model, reference = yes(pairs.p[m][mask], CUT[m]), pairs.author[m][mask]
        by_group.append(dict(measure=MEASURES[m], group=label) | scores(model, reference)
                        | dict(percent_authors=100 * reference.mean(), percent_jev=100 * model.mean()))
words = speeches(3).words

lines = ["Step 3: Jev against the authors, 80 new speeches, 145 pairs without the speaker's own party",
         result.astype(float).round(3).to_string(), "",
         "By target and by length of the speech", pd.DataFrame(by_group).round(3).to_string(index=False), "",
         f"Speeches with at least 300 words: {(words >= 300).sum()} of {len(words)}"]
save("\n".join(lines), "fig36_step3.txt")

shown = result.loc[list(LABELS)]
f, axs = ps.figure(height=2.6, ncols=2, sharey=True)
for ax, k, title, letter in ((axs[0], "f1", "F1 score", "a"), (axs[1], "kappa", "Cohen's kappa", "b")):
    for i, x in enumerate(shown.itertuples()):
        ax.plot([getattr(x, k + "_low"), getattr(x, k + "_high")], [i, i], color=ps.PURPLE, lw=1.6, zorder=2)
        ax.scatter(getattr(x, k), i, s=40, color=ps.PURPLE, edgecolor="white", lw=1.2, zorder=3,
                   label="Jev and the authors, 95% interval" if i == 0 else None)
        ax.text(1.1, i, f"{getattr(x, k):.2f}", ha="center", va="center", fontsize=8)
        if k == "f1":
            ax.scatter(x.f1_always_yes, i, s=50, marker="|", color=ps.ORANGE, lw=1.6, zorder=4,
                       label="Rule that always answers yes" if i == 0 else None)
    ps.panel(ax, letter, title)
    ax.set_xlim(0, 1.16)
    ax.set_xticks([0, .25, .5, .75, 1])
    ax.spines["bottom"].set_bounds(0, 1)
    ax.grid(axis="y", visible=False)
axs[0].set_yticks(range(len(shown)), [LABELS[m] for m in shown.index])
axs[0].set_ylim(len(shown) - .5, -.5)
handles, labels = axs[0].get_legend_handles_labels()
ps.legend_above(f, ncol=2, handles=handles, labels=labels)
ps.save(f, "validation-step3", FIGURES)

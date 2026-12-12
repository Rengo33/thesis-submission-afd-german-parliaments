"""Figure 38 (fig:validation-entry) and the numbers of Section 3.4.3 on Jev's error before and after the AfD's entry.

Error: the share of pairs with Jev's yes minus the share of the reference, in percentage points. The figure shows the error
after entry minus the error before, with a 95 percent interval from 3,000 bootstrap samples of speeches (drawn separately
in each period). Step 2: cases on which ChatGPT and Claude agree; step 3: the authors. All targets, without the speaker's
own party. The text adds precision and recall in each period.

Writes out/figures/validation-entry.pdf and out/tables/fig38_entry.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import CUT, FIGURES, MEASURES, save, scores, step2, step3, yes  # noqa: E402

REFERENCES = {"step 2": ("Step 2: chat LLMs, 400 speeches", ps.PURPLE, "o"),
              "step 3": ("Step 3: authors, 80 speeches", ps.ORANGE, "s")}


def change_in_error(d):
    """Error after entry minus error before, with its bootstrap interval; d has columns speech, after, model, reference."""
    rows = {s: (x.model - x.reference).to_numpy() for s, x in d.groupby("speech")}
    after = d.groupby("speech").after.first()
    before_ids, after_ids = after.index[~after].to_numpy(), after.index[after].to_numpy()

    def error(ids):
        return 100 * np.concatenate([rows[s] for s in ids]).mean()

    rng = np.random.default_rng(1)
    draws = [error(rng.choice(after_ids, len(after_ids))) - error(rng.choice(before_ids, len(before_ids))) for _ in range(3000)]
    return dict(n_before=int((~d.after).sum()), n_after=int(d.after.sum()), error_before=error(before_ids),
                error_after=error(after_ids), change=error(after_ids) - error(before_ids),
                low=np.percentile(draws, 2.5), high=np.percentile(draws, 97.5))


cases = {}
pairs = step3()
pairs = pairs[~pairs.own]
for m in MEASURES:
    agreed = step2(m)
    agreed = agreed[agreed.chatgpt == agreed.claude]
    cases["step 2", m] = pd.DataFrame({"speech": agreed.speech, "after": agreed.after,
                                       "model": yes(agreed.p, CUT[m]), "reference": agreed.chatgpt})
    cases["step 3", m] = pd.DataFrame({"speech": pairs.speech, "after": pairs.after,
                                       "model": yes(pairs.p[m], CUT[m]), "reference": pairs.author[m]})

result = pd.DataFrame([dict(reference=r, measure=MEASURES[m]) | change_in_error(d) for (r, m), d in cases.items()])
periods = pd.DataFrame([dict(reference=r, measure=MEASURES[m], period=label) | scores(d.model[mask], d.reference[mask])
                        for (r, m), d in cases.items() for label, mask in (("before", ~d.after), ("after", d.after))])
periods = periods[["reference", "measure", "period", "n", "precision", "recall", "kappa"]]
lines = ["Error of Jev's share (Jev minus reference, percentage points), before and after entry",
         result.round(2).to_string(index=False), "", "Precision and recall by period", periods.round(3).to_string(index=False)]
save("\n".join(lines), "fig38_entry.txt")

f, ax = ps.figure(height=2.4)
for j, (reference, (label, color, marker)) in enumerate(REFERENCES.items()):
    for i, name in enumerate(MEASURES.values()):
        x = result[(result.reference == reference) & (result.measure == name)].iloc[0]
        y = i + (j - .5) * .32
        ax.plot([x.low, x.high], [y, y], color=color, lw=1.6)
        ax.scatter(x.change, y, s=36, marker=marker, color=color, edgecolor="white", lw=1.2, zorder=3,
                   label=label if i == 0 else None)
ax.axvline(0, color="0.35", lw=.9)
ax.set_yticks(range(len(MEASURES)), list(MEASURES.values()))
ax.set_ylim(len(MEASURES) - .5, -.5)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Change in the error of Jev's share after entry (percentage points)")
ps.legend_above(ax, ncol=2)
ps.save(f, "validation-entry", FIGURES)

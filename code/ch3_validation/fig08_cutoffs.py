"""Figure 8 (fig:validation-cutoffs) and the numbers of Section 3.4.2: step 2, choosing Jev's cutoffs on 400 speeches.

The reference is the set of cases on which ChatGPT and Claude agree. For every cutoff from 0.3 to 0.95, Jev's yes or no is
compared with it; the cutoff with the highest kappa is kept (these are the cutoffs of config.py). The text also gives the
agreement of ChatGPT and Claude with each other and of Jev with each of them on all cases, the share of pairs coded yes,
a check of the chosen cutoff on random halves of the speeches, and hostile tone towards the AfD against other parties.

Writes out/figures/validation-cutoffs.pdf and out/tables/fig08_cutoffs.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import CUT, FIGURES, GRID, MEASURES, by_cutoff, kappa, save, step2, yes  # noqa: E402
from config import CUT_IMMIGRATION, CUT_LEFT_RIGHT  # noqa: E402

POSITIONS = {"classifiable": ("Can be placed left-right", CUT_LEFT_RIGHT),
             "immigration_classifiable": ("Takes a position on immigration", CUT_IMMIGRATION)}


def split_halves(d, used, draws=200):
    """Choose the cutoff on a random half of the speeches and measure kappa on the other half."""
    agreed = d[d.chatgpt == d.claude]
    speeches = np.unique(agreed.speech)
    rng = np.random.default_rng(1)
    best, held_best, held_used = [], [], []
    for _ in range(draws):
        first = agreed.speech.isin(rng.permutation(speeches)[:len(speeches) // 2])
        a, b = agreed[first], agreed[~first]
        cut = GRID[np.nanargmax([kappa(yes(a.p, c), a.chatgpt) for c in GRID])]
        best.append(cut)
        held_best.append(kappa(yes(b.p, cut), b.chatgpt))
        held_used.append(kappa(yes(b.p, used), b.chatgpt))
    return dict(best_median=np.median(best), best_p10=np.percentile(best, 10), best_p90=np.percentile(best, 90),
                kappa_other_half_best=np.mean(held_best), kappa_other_half_used=np.mean(held_used))


curves, rows, halves = {}, [], []
for m, (name, cut) in ({m: (n, CUT[m]) for m, n in MEASURES.items()} | POSITIONS).items():
    d = step2(m)
    t = by_cutoff(d)
    best = t.loc[t.kappa.idxmax()]
    assert best.cutoff == cut, (m, best.cutoff)
    rows.append(dict(measure=name, speeches=d.speech.nunique(), cases=len(d), disagree=int((d.chatgpt != d.claude).sum()),
                     cutoff=best.cutoff, kappa=best.kappa, kappa_chatgpt=best.kappa_chatgpt, kappa_claude=best.kappa_claude,
                     kappa_chatgpt_claude=best.kappa_chatgpt_claude, share_llms=best.share_llms, share_jev=best.share_jev))
    if m in MEASURES:
        curves[m] = t
        halves.append(dict(measure=name) | split_halves(d, cut))

hostile = step2("hostile")
hostile = hostile[hostile.chatgpt == hostile.claude]
hostile["jev"] = yes(hostile.p, CUT["hostile"])
afd = hostile.index.get_level_values("target") == "AfD"
towards = pd.DataFrame([dict(target=label, pairs=int(mask.sum()), kappa=kappa(hostile.jev[mask], hostile.chatgpt[mask]),
                             percent_llms=100 * hostile.chatgpt[mask].mean(), percent_jev=100 * hostile.jev[mask].mean())
                        for label, mask in (("AfD", afd), ("other parties", ~afd))])

lines = ["Step 2: Jev against ChatGPT and Claude, 400 speeches (Jev's answers for 399), without the speaker's own party",
         "cutoff with the highest kappa against the cases on which both chat LLMs agree; kappa_chatgpt, kappa_claude and",
         "kappa_chatgpt_claude on all cases; shares of pairs coded yes on the agreed cases",
         "", pd.DataFrame(rows).round(3).to_string(index=False), "",
         "Cutoff chosen on a random half of the speeches (200 draws), kappa on the other half",
         pd.DataFrame(halves).round(3).to_string(index=False), "",
         "Hostile tone towards the AfD and towards other parties (agreed cases, percent of pairs with hostile tone)",
         towards.round(2).to_string(index=False)]
save("\n".join(lines), "fig08_cutoffs.txt")

f, axs = ps.figure(height=2.6, ncols=3, sharey=True)
for ax, (m, t), letter in zip(axs, curves.items(), "abc"):
    t = t[t.cutoff <= .9]
    best = t.loc[t.kappa.idxmax()]
    ax.plot(t.cutoff, t.kappa, color=ps.PURPLE, marker="o")
    ax.axhline(best.kappa_chatgpt_claude, color="0.4", lw=1, ls=":")
    ax.axvline(best.cutoff, color="0.4", lw=.9, ls="--")
    ax.scatter(best.cutoff, best.kappa, s=45, color=ps.ORANGE, edgecolor="white", lw=1.4, zorder=5)
    ax.text(best.cutoff + .02, .06, f"Cutoff used: {best.cutoff:g}\nKappa {best.kappa:.2f}", fontsize=8, color="0.2", va="bottom")
    ax.text(.91, best.kappa_chatgpt_claude + .015, "ChatGPT and Claude", fontsize=8, color="0.35", ha="right", va="bottom",
            bbox=dict(facecolor="white", edgecolor="none", pad=.6))
    ps.panel(ax, letter, MEASURES[m])
    ax.set_xlabel("Cutoff on the probability")
    ax.set_xticks([.3, .5, .7, .9])
    ax.set_ylim(0, 1)
axs[0].set_ylabel("Agreement of Jev with the\nchat LLMs (Cohen's kappa)")
ps.save(f, "validation-cutoffs", FIGURES)

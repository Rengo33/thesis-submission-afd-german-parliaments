"""Figure 39 (fig:validation-providers, Appendix D) and Table 8 (tab:provider-comparison, Section 3.4.2): three decision
models against the chat-LLM reference, by cutoff.

Jev, the model of Google and the model of Subquadratic answered question version v6.9 on 394 speeches of step 2 (775
speech-party pairs without the speaker's own party). Reference: the pairs on which ChatGPT and Claude agree. A model's
criticism is yes when any of the six forms reaches the cutoff; a pair the model did not answer counts as no.
The table gives each model's highest kappa.

Writes out/figures/validation-providers.pdf and out/tables/fig39_tab08_providers.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import FIGURES, FORMS, coded, kappa, pair_rows, read, save, speeches  # noqa: E402

MODELS = {"Jev": ("Jev (TypeSafe)", "TypeSafe (jev-1.14.0)", .038, ps.PURPLE),
          "Google": ("Google (gemini-decision-1)", "Google (gemini-decision-1)", .091, ps.ORANGE),
          "Subquadratic": ("Subquadratic (SubQ Snap 1.2)", "Subquadratic (SubQ Snap 1.2)", .036, ps.GREY)}
PRICE = "EUR per million input tokens (TypeSafe 2026; Google 2026; LLM Reference 2026)"
CUTOFFS = np.round(np.r_[.01, .02, .03, .05, .07, np.arange(.1, .91, .05)], 2)
TITLES = {"criticism": "Criticism", "hostile": "Hostile tone"}

answers = read("provider_answers")
codes = coded(pair_rows(read("step2_codes")))
codes = codes[codes.index.get_level_values("speech_id").isin(answers.index.get_level_values("speech_id"))]
reference = codes.unstack("coder")
party = speeches(2).party
speech = reference.index.get_level_values("speech_id")
reference = reference[reference.index.get_level_values("target") != party.reindex(speech).values]

curves, best = [], []
for m, title in TITLES.items():
    agreed = reference[m].ChatGPT.where(reference[m].ChatGPT == reference[m].Claude)
    llms = kappa(reference[m].ChatGPT, reference[m].Claude)
    for model in MODELS:
        p = answers.loc[model].reindex(reference.index)
        p = p[FORMS].max(axis=1) if m == "criticism" else p.hostile_tone
        curve = pd.DataFrame({"measure": title, "model": model, "cutoff": CUTOFFS,
                              "kappa": [kappa((p >= cut).astype(float), agreed) for cut in CUTOFFS], "llms": llms})
        curves.append(curve)
        best.append(curve.loc[curve.kappa.idxmax()])
curves = pd.concat(curves)
best = pd.DataFrame(best)

table = best.pivot(index="model", columns="measure", values="kappa").loc[list(MODELS)]
cutoff = best.pivot(index="model", columns="measure", values="cutoff").loc[list(MODELS)]
table.insert(0, "price", [MODELS[m][2] for m in table.index])
table.index = [MODELS[m][1] for m in table.index]
agreed = {m: int((reference[m].ChatGPT == reference[m].Claude).sum()) for m in TITLES}
lines = [f"Three decision models, {len(reference)} pairs in {reference.index.get_level_values('speech_id').nunique()} speeches; "
         f"reference pairs (ChatGPT and Claude agree): criticism {agreed['criticism']}, hostile tone {agreed['hostile']}",
         f"price: {PRICE}; kappa at each model's best cutoff", table.round(3).to_string(), "",
         "best cutoff", cutoff.to_string(), "",
         f"ChatGPT against Claude: criticism {curves[curves.measure == 'Criticism'].llms.iloc[0]:.3f}, "
         f"hostile tone {curves[curves.measure == 'Hostile tone'].llms.iloc[0]:.3f}"]
save("\n".join(lines), "fig39_tab08_providers.txt")

f, axs = ps.figure(height=2.7, ncols=2, sharey=True)
for ax, (m, title), letter in zip(axs, TITLES.items(), "ab"):
    c = curves[curves.measure == title]
    ax.axhline(c.llms.iloc[0], color="0.4", lw=1, ls=":")
    ax.text(.91, c.llms.iloc[0] + .015, "ChatGPT and Claude", fontsize=8, color="0.35", ha="right", va="bottom")
    for model, (label, _, _, color) in MODELS.items():
        d = c[c.model == model]
        top = d.loc[d.kappa.idxmax()]
        ax.plot(d.cutoff, d.kappa, color=color, label=label)
        ax.scatter(top.cutoff, top.kappa, s=40, color=color, edgecolor="white", lw=1.2, zorder=5)
    ps.panel(ax, letter, title)
    ax.set_xlabel("Cutoff on the probability")
    ax.set_xlim(0, .92)
    ax.set_xticks([0, .1, .3, .5, .7, .9])
    ax.set_ylim(0, 1)
axs[0].set_ylabel("Agreement with the chat\nLLMs (Cohen's kappa)")
ps.legend_above(f, ncol=3, handles=axs[0].get_legend_handles_labels()[0])
ps.save(f, "validation-providers", FIGURES)

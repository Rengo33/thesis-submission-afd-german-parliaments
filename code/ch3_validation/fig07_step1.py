"""Figure 7 (fig:validation-step1) and the numbers of Section 3.4.1: step 1, four authors and three chat LLMs on 20 speeches.

For each measure: Cohen's kappa between every two of the four authors (blind codes; lowest, highest and mean of the six
pairs), and the kappa between the majority of the authors (more than half of those who answered) and the majority of
ChatGPT, Claude and Gemini (two of three). Cases without a majority are left out. The text also gives the number of
pairs with a majority of the authors, and how closely Jev agrees with each author on the main topic.

Writes out/figures/validation-step1.pdf and out/tables/fig07_step1.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import (AUTHORS, CHAT_LLMS, FIGURES, FORMS, coded, jev_speeches, kappa, pair_rows, read, save,  # noqa: E402
                    speech_rows)

LABELS = {"criticism": "Criticism", "hostile": "Hostile tone", "personal": "Personal criticism",
          "direction": "Overall judgment\n(direction)", "classifiable": "Speech can be placed\nleft–right",
          "immigration_classifiable": "Speech takes a position\non immigration", "topic": "Main topic"}


def direction(b):
    """Overall judgment of a party: -1 criticism only, 1 praise only, 0 no judgment; open when a coder ticked both or
    judged without ticking either, because the codes do not say which way the judgment goes."""
    b = b.fillna(0)
    b = b.where(b.evaluation == 1, 0)
    critical = (b[FORMS + ["delegitimisation"]] == 1).any(axis=1)
    praise = b.praise == 1
    return pd.Series(np.select([critical & praise, critical, praise, b.evaluation == 1], [np.nan, -1., 1., np.nan], 0.),
                     index=b.index)


def majority(answers, needed):
    """Per case, the value given by at least needed(n) of the n coders who answered; missing if no value has that many."""
    def one(row):
        counts = row.dropna().value_counts()
        if len(counts) and counts.iloc[0] >= needed(len(row.dropna())):
            return counts.index[0]
        return np.nan
    return answers.apply(one, axis=1)


codes = read("step1_codes")
pairs = pair_rows(codes)
answers = coded(pairs).assign(direction=direction(pairs))
answers = {m: answers[m].unstack("coder") for m in answers}
answers |= {q: speech_rows(codes)[q].unstack("coder") for q in ("classifiable", "immigration_classifiable", "topic")}

rows = []
for m, a in answers.items():
    authors = majority(a[AUTHORS], lambda n: max(n // 2 + 1, 2))   # more than half, and at least two
    llms = majority(a[CHAT_LLMS], lambda n: 2)
    pairwise = [kappa(a[x], a[y]) for i, x in enumerate(AUTHORS) for y in AUTHORS[:i]]
    rows.append(dict(measure=m, cases=len(a), majority_cases=authors.notna().sum(), mean=np.mean(pairwise),
                     low=min(pairwise), high=max(pairwise), majorities=kappa(authors, llms),
                     same_answer=(authors == llms).sum()))
t = pd.DataFrame(rows).set_index("measure")

topic = answers["topic"]
jev_topic = jev_speeches().topic.reindex(topic.index)
jev_topic_kappa = np.mean([kappa(topic[a], jev_topic) for a in AUTHORS])

lines = ["Step 1: 20 speeches, four authors (blind) and ChatGPT, Claude, Gemini",
         "kappa between two authors (mean, lowest and highest of six pairs); majority of the authors against majority of the LLMs",
         "", t.round(2).to_string(), "",
         f"Main topic, Jev against each author, mean kappa: {jev_topic_kappa:.2f}"]
save("\n".join(lines), "fig07_step1.txt")

f, ax = ps.figure(height=3.6)
for i, (m, x) in enumerate(t.iterrows()):
    ax.plot([x.low, x.high], [i, i], color="0.75", lw=5, solid_capstyle="round", zorder=1,
            label="Two authors: lowest to highest pair" if i == 0 else None)
    ax.scatter(x["mean"], i, s=48, color=ps.GREY, edgecolor="white", lw=1.2, zorder=3,
               label="Two authors: mean of the six pairs" if i == 0 else None)
    ax.scatter(x.majorities, i, s=62, marker="D", color=ps.PURPLE, edgecolor="white", lw=1.2, zorder=4,
               label="Majority of the authors and majority of the LLMs" if i == 0 else None)
    ax.text(1.06, i, f"{x['mean']:.2f}", ha="center", va="center", color="0.35", fontsize=8)
    ax.text(1.24, i, f"{x.majorities:.2f}", ha="center", va="center", color="0.1", fontsize=8)
ax.text(1.06, -.85, "Two authors", ha="center", va="center", fontsize=8, color="0.35")
ax.text(1.24, -.85, "Majorities", ha="center", va="center", fontsize=8, color="0.1")
ax.set_yticks(range(len(t)), [LABELS[m] for m in t.index])
ax.set_ylim(len(t) - .5, -1.2)
ax.set_xlim(-.1, 1.3)
ax.set_xticks([0, .2, .4, .6, .8, 1])
ax.spines["bottom"].set_bounds(0, 1)
ax.grid(axis="y", visible=False)
ax.axvline(0, color="0.6", lw=.8)
ax.set_xlabel("Agreement (Cohen's kappa)")
ps.legend_above(ax, ncol=2)
ps.save(f, "validation-step1", FIGURES)

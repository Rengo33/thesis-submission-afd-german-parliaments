"""Figure 5 (Section 3.3): a decision model compared with a generative LLM, and the three question types."""
from common import FIGURES, FILL, arrow, box, canvas, note, ps

COLUMNS = [.1, 4.2, 8.3, 12.4]     # left edges of the four boxes of each row
BOX_W = 3.5

f, ax = canvas(9.6)
ax.text(.1, 9.25, "Generative LLM", ha="left", va="center", fontsize=9, fontweight="bold")
generative = [("Text\n+ prompt", {}), ("Generative\nLLM", {"fill": FILL}), ("Free text\n(and explanation)", {}), ("Parse text\ninto a label", {"dashed": True})]
for x, (text, kw) in zip(COLUMNS, generative):
    box(ax, x, 7.1, BOX_W, 1.45, body=text, **kw)
for x in COLUMNS[:3]:
    arrow(ax, x + BOX_W, 7.825, x + 4.1, 7.825)
note(ax, 8, 6.15, "The label must be extracted from free text;\nthe answer format is not fixed in advance.")
ax.plot([.1, 15.9], [5.2, 5.2], color="0.55", lw=.8, ls=(0, (1, 2)))

ax.text(.1, 4.75, "Decision model", ha="left", va="center", fontsize=9, fontweight="bold")
decision = [("Text\n+ fixed question", {}), ("Decision model:\nno text, code,\nor explanations", {"fill": FILL}),
            ("Typed answer\nwith\nprobabilities", {}), ("Cutoff on\nprobability,\nset afterwards", {"fill": FILL})]
for x, (text, kw) in zip(COLUMNS, decision):
    box(ax, x, 2.55, BOX_W, 1.75, body=text, **kw)
for x in COLUMNS[:3]:
    arrow(ax, x + BOX_W, 3.425, x + 4.1, 3.425)

# the three question types hang from one bracket below the typed answer
type_left = [.4, 5.7, 11.0]
type_w = 4.6
mids = [x + type_w / 2 for x in type_left]
ax.plot([mids[0], mids[-1]], [1.95, 1.95], color="black", lw=.8)
for m in mids:
    ax.plot([m, m], [1.95, 1.6], color="black", lw=.8)
arrow(ax, 10.05, 2.55, 10.05, 1.95)
note(ax, 10.2, 2.25, "three question types", ha="left")
for x, text in zip(type_left, ["Noul\nyes/no:\nP(yes)", "Score\nordered levels:\nP(level)", "Choice\none of a set:\nP(option)"]):
    box(ax, x, .1, type_w, 1.5, body=text, fill=FILL)
ps.save(f, "decision-model-flow", FIGURES)

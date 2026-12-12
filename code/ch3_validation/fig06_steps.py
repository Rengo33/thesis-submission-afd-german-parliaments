"""Figure 6 (fig:validation-steps), Section 3.4: the three steps of the validation, with the number of speeches in each.

Writes out/figures/validation-steps.pdf.
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import style as ps  # noqa: E402
from common import FIGURES, speeches  # noqa: E402

STEPS = [("Step 1", "{} speeches", "Four authors and\nthree chat LLMs", "Do the chat LLMs code\nlike human readers?"),
         ("Step 2", "{} speeches", "Two chat LLMs and\nthe decision model", "From which probability on\ndoes an answer count as yes?"),
         ("Step 3", "{} new speeches", "Four authors and\nthe decision model", "Does the result hold on\nspeeches not used before?")]
ARROWS = ["LLMs as\nreference", "cutoffs\nfixed"]

f, ax = ps.figure(height=2.2)
ax.set_xlim(0, 100)
ax.set_ylim(0, 38)
ax.axis("off")
for i, (step, count, coders, question) in enumerate(STEPS):
    x = 1 + i * 36
    last = i == len(STEPS) - 1
    text = "white" if last else "0.1"
    ax.add_patch(FancyBboxPatch((x, 14), 26, 22, boxstyle="round,pad=0,rounding_size=1.4",
                                fc=ps.PURPLE if last else ps.PURPLE_LIGHT, ec=ps.PURPLE, lw=1))
    ax.text(x + 13, 31.5, step, ha="center", va="center", fontsize=9, weight="bold", color=text)
    ax.text(x + 13, 26.4, count.format(len(speeches(i + 1))), ha="center", va="center", fontsize=9, color=text)
    ax.text(x + 13, 19, coders, ha="center", va="center", fontsize=8, color=text)
    ax.text(x + 13, 6.5, question, ha="center", va="center", fontsize=8, style="italic", color="0.25")
    if i:
        ax.annotate("", (x - .6, 25), (x - 9.4, 25), arrowprops=dict(arrowstyle="-|>", color="0.3", lw=1.2))
        ax.text(x - 5, 29.8, ARROWS[i - 1], ha="center", va="center", fontsize=8, color="0.3")
ps.save(f, "validation-steps", FIGURES)

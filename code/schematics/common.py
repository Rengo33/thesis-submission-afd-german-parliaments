"""Drawing helpers for the schematic figures: a canvas measured in centimetres, boxes and arrows."""
import sys
from pathlib import Path

from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import style as ps  # noqa: E402
from config import OUT  # noqa: E402

plt = ps.plt
FIGURES = OUT / "figures"
WIDTH_CM = 16.0          # canvas width = text width
LINE_CM = 0.42           # line height of 9 pt text
FILL = "0.94"            # neutral box
DARKFILL = "0.84"        # highlighted box (hypotheses, observed cells, analysis samples)


def canvas(height_cm):
    """A figure at the text width whose axes are measured in centimetres, without frame or ticks."""
    f = plt.figure(figsize=(ps.WIDTH, height_cm / 2.54), layout="none")
    ax = f.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, WIDTH_CM)
    ax.set_ylim(0, height_cm)
    ax.axis("off")
    return f, ax


def box(ax, x, y, w, h, title=None, body=None, fill="white", dashed=False, title_size=9, body_size=8.5):
    """A rounded box with its lower-left corner at (x, y): a bold title above a body, or a single text centred."""
    style = (0, (3, 2)) if dashed else "-"
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.18", fc=fill, ec="black", lw=.8, ls=style))
    centre = x + w / 2
    if title and body:
        title_lines = title.count("\n") + 1
        ax.text(centre, y + h - .22, title, ha="center", va="top", fontsize=title_size, fontweight="bold", linespacing=1.1)
        ax.text(centre, y + (h - .22 - title_lines * LINE_CM) / 2, body, ha="center", va="center", fontsize=body_size, linespacing=1.15)
    elif title:
        ax.text(centre, y + h / 2, title, ha="center", va="center", fontsize=title_size, fontweight="bold", linespacing=1.15)
    else:
        ax.text(centre, y + h / 2, body, ha="center", va="center", fontsize=body_size, linespacing=1.15)


def arrow(ax, x0, y0, x1, y1, dotted=False):
    style = (0, (1.5, 1.5)) if dotted else "-"
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color="black", lw=.8, ls=style, shrinkA=0, shrinkB=0, mutation_scale=9))


def note(ax, x, y, text, ha="center"):
    """Italic 8 pt remark between boxes."""
    ax.text(x, y, text, ha=ha, va="center", fontsize=8, style="italic", linespacing=1.2)

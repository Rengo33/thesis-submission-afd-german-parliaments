"""The figure style of the thesis: every figure is drawn at the text width (16 cm) and included unscaled.

Use in a figure script:

    import style as ps
    f, ax = ps.figure(height=2.6)                 # full text width; ps.figure(ncols=2) for two panels
    ax.plot(x, y, color=ps.PARTY["SPD"], label=ps.NAME["SPD"])
    ps.entry_line(ax)                             # AfD entry at x = 0
    ps.save(f, "ch4-h2-agenda", out_dir)          # vector PDF at its true size, plus a PNG preview

Rules (the paper includes every figure at \\textwidth = 16 cm, so the figure is drawn at that width and never scaled):
- Width: 6.3 in (16.0 cm). Heights: 2.4 to 3.2 in for one row of panels, up to 5.5 in for two rows.
- Font: STIX (Times-like, bundled with matplotlib, so every machine draws the same); 9 pt labels, 8 pt ticks and legends.
- Party colours from PARTY, the same in every figure; established parties as a group in ESTABLISHED (dark grey),
  comparisons in GREY. Blue is the AfD's colour: two categories that are not parties (East and West, applause and
  heckles, state parliaments and federal parliament) take PURPLE and ORANGE, then GREY, so that no line reads as the AfD.
- Frame: left and bottom axes only; light horizontal grid only.
- Legends: outside or above the data (ps.legend_above), never over lines or bars.
- Axes: every y-axis names its unit; time axes in whole years or "Quarters since the AfD's first sitting";
  AfD entry as a dashed vertical line (entry_line).
- Panels: titles "(a) ...", "(b) ...", left-aligned (ps.panel).
- Output: PDF (fonts embedded), no bbox_inches="tight" (it would change the width).
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

WIDTH = 6.3  # inches, = \textwidth (16 cm)

PARTY = {
    "CDU": "#1a1a1a", "SPD": "#c8102e", "GRUENE": "#3a8a3a", "LINKE": "#b0136e",
    "FDP": "#d6a700", "FW": "#e07b00", "BSW": "#7b2d8b", "AfD": "#1f6fb2",
}
NAME = {
    "CDU": "CDU/CSU", "SPD": "SPD", "GRUENE": "Greens", "LINKE": "Die Linke",
    "FDP": "FDP", "FW": "Freie Wähler", "BSW": "BSW", "AfD": "AfD",
}
# the same colours under the names used in the text and in some scripts
for _k, _v in list(NAME.items()):
    PARTY[_v] = PARTY[_k]
PARTY.update({"CSU": PARTY["CDU"], "Grüne": PARTY["GRUENE"], "Linke": PARTY["LINKE"], "The Greens": PARTY["GRUENE"]})

ESTABLISHED = "#3a3a3a"  # the established parties as one group, next to the AfD
GREY = "#8a8a8a"         # comparison series (ordinary elections, other parties)
LIGHT = "#d0d0d0"        # bars or bands in the background
BLUE, ORANGE = "#1f6fb2", "#d9622b"   # BLUE is the AfD's colour and labels nothing else (the decision model in the validation figures is PURPLE)
PURPLE_LIGHT = "#efedf5"  # light fill next to PURPLE (validation-steps)
PURPLE = "#6a51a3"       # first of two non-party categories, next to ORANGE (East / West, applause / heckles); never blue
SHADE = "0.93"           # shaded periods: years of the first entries, the traffic-light coalition
SHADE_PANDEMIC = "#f6ebe3"

RC = {
    "font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix",
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "axes.titlelocation": "left",
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8, "legend.title_fontsize": 8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "0.35", "axes.linewidth": 0.7,
    "xtick.color": "0.25", "ytick.color": "0.25", "xtick.major.width": 0.7, "ytick.major.width": 0.7,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "0.9", "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 1.6, "lines.markersize": 3.8, "errorbar.capsize": 0,
    "legend.frameon": False, "legend.handlelength": 1.8,
    "figure.dpi": 100, "savefig.dpi": 200, "pdf.fonttype": 42, "ps.fonttype": 42,
    "figure.constrained_layout.use": True,
}
plt.rcParams.update(RC)


def figure(height=2.8, ncols=1, nrows=1, width=WIDTH, **kw):
    """A figure at the full text width (or `width` inches), with constrained layout."""
    f, ax = plt.subplots(nrows, ncols, figsize=(width, height), **kw)
    return f, ax


def panel(ax, letter, title=""):
    ax.set_title(f"({letter}) {title}".strip())


def entry_line(ax, x=0, label=None, y=None):
    """The AfD's entry: dashed vertical line, optionally labelled near the top."""
    ax.axvline(x, color="0.3", lw=0.9, ls="--", zorder=1)
    if label:
        ax.text(x, ax.get_ylim()[1] if y is None else y, " " + label, fontsize=8, color="0.3", va="top", ha="left")


def zero_line(ax, horizontal=True):
    (ax.axhline if horizontal else ax.axvline)(0, color="0.45", lw=0.8, zorder=1)


def legend_above(ax_or_fig, ncol=4, **kw):
    """Legend in one row above the plot (figure legend if a Figure is given)."""
    if isinstance(ax_or_fig, plt.Figure):
        return ax_or_fig.legend(loc="outside upper center", ncol=ncol, **kw)
    return ax_or_fig.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncol=ncol, borderaxespad=0, **kw)


def save(f, name, out_dir, png=True):
    """Vector PDF at the true size (and a PNG preview); closes the figure."""
    os.makedirs(out_dir, exist_ok=True)
    f.savefig(os.path.join(out_dir, name + ".pdf"))
    if png:
        f.savefig(os.path.join(out_dir, name + ".png"), dpi=200, facecolor="white")
    plt.close(f)
    return os.path.join(out_dir, name + ".pdf")

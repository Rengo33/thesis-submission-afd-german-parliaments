"""Figure 33 (Chapter 5): the established parties' reactions to the AfD's issues and to the AfD as a party."""
from common import DARKFILL, FIGURES, box, canvas, ps

COL_X = [.1, 3.95, 10.0]
COL_W = [3.5, 5.7, 5.9]
ROW_Y = [5.65, 3.05, .45]
ROW_H = 2.3
CELLS = [   # row, column, title, body, style
    (0, 1, "Compatible, not shown", "no detectable increase in speeches\non immigration in the first year", {}),
    (0, 2, "Not ignored", "named and criticised\nin every parliament", {}),
    (1, 1, "Not at entry", "no detectable move towards the AfD;\nlater waves shared by all parties", {}),
    (1, 2, None, "No cooperation\n(Brandmauer)", {}),
    (2, 1, None, "Not observed", {"dashed": True}),
    (2, 2, "Criticised sharply", "87 percent of mentions,\nhostile in 63 percent", {"fill": DARKFILL}),
]

f, ax = canvas(9.4)
box(ax, COL_X[1], 8.3, COL_W[1], 1.0, "Towards the AfD's issues")
box(ax, COL_X[2], 8.3, COL_W[2], 1.0, "Towards the AfD as a party")
for y, (strategy, meaning) in zip(ROW_Y, [("Dismissive", "(ignore)"), ("Accommodative", "(take over)"), ("Adversarial", "(oppose)")]):
    box(ax, COL_X[0], y, COL_W[0], ROW_H, strategy, meaning)
for row, col, title, body, kw in CELLS:
    box(ax, COL_X[col], ROW_Y[row], COL_W[col], ROW_H, title, body, body_size=9, **kw)
ps.save(f, "discussion-strategy", FIGURES)

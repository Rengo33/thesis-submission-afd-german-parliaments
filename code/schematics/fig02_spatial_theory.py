"""Figure 2 (Section 2.4): the spatial model of party competition, its extensions, and the three hypotheses."""
from common import DARKFILL, FIGURES, FILL, arrow, box, canvas, note, ps

f, ax = canvas(10.2)
box(ax, 4.3, 8.3, 7.4, 1.75, "The spatial model (Downs 1957)", "Parties are positions on a policy dimension\nand compete by moving along it", fill=FILL)
note(ax, 8, 7.75, "extended by")
box(ax, .1, 4.85, 5.3, 2.6, "Issue-based responses\n(Meguid 2005)", "Position, salience and ownership\nof the issue: dismissive,\naccommodative or adversarial")
box(ax, 5.95, 5.15, 4.1, 2.0, "“Parroting\nthe pariah”", "accommodate and\nostracise at once")
box(ax, 10.6, 4.85, 5.3, 2.6, "Non-issue response (van\nSpanje and de Graaf 2018)", "How the challenger is treated\nas a party: ostracism or\ncooperation (Heinze 2022)")
arrow(ax, 6.0, 8.3, 2.75, 7.45)
arrow(ax, 10.0, 8.3, 13.25, 7.45)
arrow(ax, 5.4, 6.15, 5.95, 6.15)
arrow(ax, 10.6, 6.15, 10.05, 6.15)

ax.text(.1, 4.35, "This thesis", ha="left", va="center", fontsize=9, fontweight="bold")
box(ax, .1, .1, 5.3, 3.0, "H2: positions", "Average left–right position and\ndistance in speeches; share of\nspeeches on the AfD's issues", fill=DARKFILL)
box(ax, 5.95, .1, 4.1, 3.0, "H1a: among\nthe others", "criticism among the\nmainstream parties", dashed=True)
box(ax, 10.6, .1, 5.3, 3.0, "H1b: the AfD as a target", "How often and how harshly\nthe AfD is criticised\nwhen it is named", fill=DARKFILL)
arrow(ax, 2.75, 4.85, 2.75, 3.1, dotted=True)
arrow(ax, 13.25, 4.85, 13.25, 3.1, dotted=True)
ps.save(f, "two-faces-spatial-theory", FIGURES)

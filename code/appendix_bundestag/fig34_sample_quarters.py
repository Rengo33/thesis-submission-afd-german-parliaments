"""Figure 34 (fig:bt-sample-quarters, Appendix B.1): speeches by members of the federal parliament per quarter, 2009-2026.

The federal analysis sample (members of parliament, 100+ words) per quarter and party, with the AfD's entry quarter
(Q4 2017, left out of the comparison before and after entry) and the two changes of source: Open Discourse to CPP-BT on
22 Oct 2013, CPP-BT to the official XML records on 16 Jan 2026.
"""
import sqlite3

from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from common import DB, FIGURES, ps

ORDER = ["CDU", "SPD", "GRUENE", "LINKE", "FDP", "BSW", "AfD"]
ENTRY_QUARTER = 2017.75
SOURCE_CHANGES = [(2013 + 294 / 365, "CPP-BT"), (2026 + 15 / 365, "XML")]

counts = {}
query = "SELECT year + (quarter - 1) / 4.0, party, COUNT(*) FROM speech WHERE chamber = 'bundestag' GROUP BY 1, 2"
for start, party, n in sqlite3.connect(DB).execute(query):
    counts.setdefault(start, {})[party] = n
quarters = sorted(counts)

f, ax = ps.figure(height=2.9)
bottom = [0] * len(quarters)
for party in ORDER:
    n = [counts[q].get(party, 0) for q in quarters]
    ax.bar([q + .125 for q in quarters], n, width=.2, bottom=bottom, color=ps.PARTY[party], lw=0, label=ps.NAME[party])
    bottom = [b + k for b, k in zip(bottom, n)]
ax.axvspan(ENTRY_QUARTER, ENTRY_QUARTER + .25, color=ps.LIGHT, lw=0, zorder=0)
ps.entry_line(ax, ENTRY_QUARTER)
for x, _ in SOURCE_CHANGES:
    ax.axvline(x, color="0.3", lw=0.8, ls=":", zorder=1)
top = max(bottom) * 1.08
ax.set_ylim(0, top)
for x, source in [(2009, "Open Discourse")] + SOURCE_CHANGES:
    ax.text(x + .08, top, source, fontsize=8, color="0.3", va="top")
ax.set_xlim(2008.9, 2027.1)
ax.set_xticks(range(2009, 2027, 2))
ax.set_ylabel("Speeches per quarter")
handles = [Patch(color=ps.PARTY[p], label=ps.NAME[p]) for p in ORDER] + [
    Patch(color=ps.LIGHT, label="Entry quarter (left out)"),
    Line2D([], [], color="0.3", lw=.9, ls="--", label="AfD enters"),
    Line2D([], [], color="0.3", lw=.8, ls=":", label="Change of source")]
ps.legend_above(f, ncol=5, handles=handles)
ps.save(f, "bundestag-sample-quarters", FIGURES)

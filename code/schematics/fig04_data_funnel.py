"""Figure 4 (Section 3.2): from the official records to the analysis samples, state and federal parliaments, 2009-2026.

Sittings, contributions and interjections come from the records (data/ of the deposit, written by data/prepare/data.py);
eligible speeches (100+ words, eight party groups, speaker and party identified) and the analysis samples of members of
parliament come from the scored tables.
"""
import pandas as pd

from common import DARKFILL, FIGURES, FILL, arrow, box, canvas, ps
from config import DATA


def true(column):
    return column.astype(str).str.lower().isin(["true", "1"])


sittings = pd.read_csv(DATA / "data/sittings.csv.gz")
contributions = {"state": len(pd.read_csv(DATA / "data/contributions_state.csv.gz", usecols=["kind"])),
                 "federal": len(pd.read_csv(DATA / "data/contributions_federal.csv.gz", usecols=["role"]))}
state = pd.read_csv(DATA / "state/speech.csv.gz", usecols=["role", "analysis_ok_incl_gov"])
state = state[true(state.analysis_ok_incl_gov)]
federal = pd.read_csv(DATA / "federal/speech.csv.gz", usecols=["role", "main_sample"])
federal = federal[federal.main_sample.eq(1)]

text = {}
for chamber, eligible in (("state", state), ("federal", federal)):
    s = sittings[sittings.chamber.eq(chamber)]
    interjections = s.interjections.sum()
    linked = s.linked.sum() / interjections
    mps = int(eligible.role.eq("mp").sum())
    government = int(eligible.role.eq("government").sum())
    print(f"{chamber}: {len(s):,} sittings, {contributions[chamber]:,} contributions, {interjections:,} interjections "
          f"({100 * linked:.1f}% linked), {len(eligible):,} eligible, {mps:,} MPs, {government:,} government members")
    text[chamber] = [
        f"Official records\n{len(s):,} sittings, Jan 2009 to Nov 2026",
        f"{contributions[chamber]:,} contributions\n{interjections / 1e6:.2g} million interjections, "
        + ("all linked" if linked == 1 else f"{100 * linked:.1f}% linked"),
        f"{len(eligible):,} eligible speeches\n{mps:,} MPs, {government:,} government members",
        f"Analysis sample\n{mps:,} speeches by members of parliament",
    ]

f, ax = canvas(10.6)
COLUMNS = ((4.0, "Sixteen state parliaments", text["state"], "Filters: 100+ words,\neight party groups"),
           (12.0, "Federal parliament", text["federal"], "Filters: 100+ words, speaker\nand party identified"))
LEVELS = [8.35, 6.15, 2.75, .2]   # lower edges of the four boxes
for centre, head, boxes, filters in COLUMNS:
    ax.text(centre, 10.2, head, ha="center", va="center", fontsize=9, fontweight="bold")
    for i, (y, t) in enumerate(zip(LEVELS, boxes)):
        box(ax, centre - 3.7, y, 7.4, 1.2, body=t, fill=DARKFILL if i == 3 else FILL)
    for y0, y1 in zip(LEVELS[:-1], LEVELS[1:]):
        arrow(ax, centre, y0, centre, y1 + 1.2)
    ax.text(centre + .25, (6.15 + 3.95) / 2, filters, ha="left", va="center", fontsize=8, style="italic", linespacing=1.2)
ps.save(f, "data-funnel", FIGURES)

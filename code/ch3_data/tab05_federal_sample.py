"""Table 5 (Section 3.2): speeches by members of the federal parliament, by party and legislative term, 2009-2026.

Speeches of 100+ words (the federal analysis sample); the last row counts the government members' speeches.
"""
import pandas as pd

from common import NAME, save
from config import DATA

ORDER = ["CDU", "SPD", "GRUENE", "LINKE", "FDP", "AfD", "BSW"]

d = pd.read_csv(DATA / "federal/speech.csv.gz", usecols=["wp", "party", "role", "main_sample"])
d = d[d.main_sample.eq(1)]
mps = d[d.role.eq("mp")]
table = pd.crosstab(mps.party, mps.wp, margins=True, margins_name="Total").reindex(ORDER + ["Total"])
table.index = [NAME.get(p, p) for p in table.index]
government = d[d.role.eq("government")].wp.value_counts()
table.loc["Government members"] = [*government.reindex(table.columns[:-1]).values, government.sum()]
table.columns.name = "Legislative term"
save(table.map(lambda n: f"{n:,}" if n else "--").to_string(), "tab05_federal_sample.txt")

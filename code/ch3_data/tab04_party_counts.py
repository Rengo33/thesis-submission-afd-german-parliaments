"""Table 4 (Section 3.2): eligible speeches by members of state parliaments, by party and period, 2009-2026.

Periods: before the AfD's first entry (to 28 Sep 2014, the day before its first sitting, in Saxony), while it entered
the parliaments (29 Sep 2014 to 17 Jan 2019), and after its last entry (from 18 Jan 2019, first sitting in Hesse).
"""
import pandas as pd

from common import NAME, save, state_speeches

ORDER = ["CDU", "SPD", "GRUENE", "LINKE", "FDP", "AfD", "FW", "BSW"]
PERIODS = ["Before the AfD", "AfD entering", "After the last entry"]

d = state_speeches(["party", "date", "analysis_ok"])
d = d[d.analysis_ok]
d["period"] = pd.cut(pd.to_datetime(d.date), [pd.Timestamp("2000-01-01"), pd.Timestamp("2014-09-29"), pd.Timestamp("2019-01-18"),
                                              pd.Timestamp("2030-01-01")], right=False, labels=PERIODS)
table = pd.crosstab(d.party, d.period, margins=True, margins_name="Total").reindex(ORDER + ["Total"])
table.index = [NAME.get(p, p) for p in table.index]
save(table.map(lambda n: f"{n:,}" if n else "--").to_string(), "tab04_party_counts.txt")

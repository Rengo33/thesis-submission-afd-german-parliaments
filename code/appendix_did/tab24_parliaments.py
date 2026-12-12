"""Table 25 (tab:parliaments), Appendix E: the sixteen state parliaments before the AfD entered.

Per parliament, the term before entry: quarter of entry (first sitting with the AfD), seats and parties besides CDU/CSU,
SPD and Greens (the Federal Returning Officer's results, spec/party_representation_register.json), the government in
office before the first sitting with the AfD (spec/state_timeline_2008_2019.json), and the mean number of speeches per
quarter by the CDU/CSU, SPD, Greens and Die Linke in the year before entry (members of parliament and government
members, speeches of 100 words or more, quarters with speeches; Brandenburg has no sitting in the last quarter before
entry).

Writes out/tables/tab24_parliaments.txt.
"""
import json
import re

import pandas as pd

import common as m
from common import G, h1a

PARTY = {"CDU": "CDU", "CSU": "CSU", "SPD": "SPD", "GRUENE": "Greens", "LINKE": "Die Linke", "FDP": "FDP", "FW": "Freie Wähler",
         "SSW": "SSW", "NPD": "NPD", "BIW": "BIW", "PIRATEN": "Pirates", "FREIE WÄHLER": "Freie Wähler"}
MAIN = {"CDU", "CSU", "SPD", "GRUENE"}

register = json.loads((h1a.SPEC / "party_representation_register.json").read_text())["states"]
speeches = h1a.S[h1a.S.party.isin(h1a.FOUR) & h1a.S.event_quarter.between(-4, -1)]
per_quarter = speeches.groupby(["state", "event_quarter"]).size().groupby("state").mean()

rows = []
for r in register:
    s = r["state"]
    before = r["previous"]
    first_sitting = pd.Timestamp(r["first_sitting"])
    governments = [g for g in h1a.TIMELINE[s]["governments"] if pd.Timestamp(g["from"]) < first_sitting]
    cabinet = max(governments, key=lambda g: g["from"])["parties"]
    others = [PARTY[p] for p in ("FDP", "LINKE") if before["seats"][p] > 0]
    named = re.search(r"([A-ZÄÖÜ][A-ZÄÖÜ ]*[A-ZÄÖÜ])\s+\d+\s*$", before["source_row"])      # a further party in the source row
    if named:
        others.append(PARTY[named.group(1)])
    others += [PARTY[p] for p in cabinet if p not in MAIN and PARTY[p] not in others]
    rows.append({"first_sitting": first_sitting, "State": h1a.NAME[s], "Entry": f"{G[s] // 4}Q{G[s] % 4 + 1}",
                 "Seats": before["total_seats"], "Other parties": ", ".join(others) or "--",
                 "Government": "--".join(PARTY[p] for p in cabinet), "Speeches": round(per_quarter[s])})
table = pd.DataFrame(rows).sort_values("first_sitting").drop(columns="first_sitting")
text = table.to_string(index=False)
print(text)
m.write("tab24_parliaments.txt", [text])

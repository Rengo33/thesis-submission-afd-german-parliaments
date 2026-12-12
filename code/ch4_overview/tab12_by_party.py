"""Table 12 (Section 4.1): the speeches by party, state parliaments 2009-2026.

Per party: number of speeches; share of all its speeches that criticise any established party; the same for one given
established party, averaged over the established parties it can criticise (the Freie Wähler not counted as a target);
share of its speeches that criticise the AfD, in quarters with the AfD seated; mean left-right and immigration position
of its speeches with a clear position.
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DB, ESTABLISHED, OUT

ROWS = ["CDU", "LINKE", "FDP", "GRUENE", "SPD", "AfD"]   # order of the table
NAME = {"CDU": "CDU/CSU", "LINKE": "Die Linke", "FDP": "FDP", "GRUENE": "The Greens", "SPD": "SPD", "AfD": "AfD"}

con = sqlite3.connect(DB)
speeches = pd.read_sql("SELECT sid, party, afd_seated, lr, lr_ok, imm, imm_pos_ok FROM speech WHERE chamber = 'landtag'", con)
pairs = pd.read_sql("SELECT sid, target, crit FROM pair WHERE chamber = 'landtag'", con)

critical = pairs[pairs.crit == 1]
criticises_established = set(critical.sid[critical.target.isin(ESTABLISHED)])
criticises_afd = set(critical.sid[critical.target == "AfD"])
criticises_target = {t: set(critical.sid[critical.target == t]) for t in ESTABLISHED}

rows = []
for party in ROWS:
    own = speeches[speeches.party == party]
    targets = [t for t in ESTABLISHED if t not in (party, "FW")]
    rows.append({
        "Party": NAME[party],
        "Speeches": len(own),
        "Any": 100 * own.sid.isin(criticises_established).mean(),
        "One given party": np.mean([100 * own.sid.isin(criticises_target[t]).mean() for t in targets]),
        "Criticises the AfD": np.nan if party == "AfD" else 100 * own.sid[own.afd_seated == 1].isin(criticises_afd).mean(),
        "Left-right": own.lr[own.lr_ok == 1].mean(),
        "Immigration": own.imm[own.imm_pos_ok == 1].mean(),
    })
table = pd.DataFrame(rows)
text = table.to_string(index=False, formatters={
    "Speeches": "{:,}".format, "Any": "{:.1f}".format, "One given party": "{:.1f}".format,
    "Criticises the AfD": lambda v: "--" if pd.isna(v) else f"{v:.1f}","Left-right": "{:.2f}".format, "Immigration": "{:.2f}".format})
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "tab12_by_party.txt").write_text(text + "\n")

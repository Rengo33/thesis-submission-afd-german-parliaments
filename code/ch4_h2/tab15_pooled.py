"""Table 15 (Section 4.2.3): change in the positions of the established parties at entry, the main test of H2.

Per state parliament, year after minus year before entry: the common movement (mean over the established parties of
their change in position) and the distance between them (average distance of each party from the mean of the others).
Mean over parliaments with at least two qualifying parties, 95 percent t interval. Left-right is the main test,
immigration a further outcome. Also prints the same with the Freie Wähler included (the text: "about 0.01 points").
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import FIVE, entry_year_speeches, party_positions, pooled_changes, t_interval
from config import OUT

speeches = entry_year_speeches()
rows = []
for label, parties in (("five established parties", FIVE), ("with the Freie Wähler", FIVE + ["FW"])):
    for scale, scale_name in (("lr", "Left-right"), ("imm", "Immigration")):
        changes = pooled_changes(party_positions(speeches, scale, parties))
        for component, component_name in (("common", "Common movement"), ("distance", "Distance")):
            mean, low, high, n = t_interval(changes[component])
            rows.append({"parties": label, "scale": scale_name, "component": component_name,
                         "change": f"{mean:+.3f}", "interval": f"[{low:+.3f}, {high:+.3f}]", "parliaments": n})
text = pd.DataFrame(rows).to_string(index=False)
print(text)
(OUT / "tables").mkdir(parents=True, exist_ok=True)
(OUT / "tables" / "tab15_pooled.txt").write_text(text + "\n")

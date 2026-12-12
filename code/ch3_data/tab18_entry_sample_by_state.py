"""Table 18 (tab:data-state-coverage, Appendix A.6): speeches in the entry sample by state.

Speeches of 100+ words by members of parliament in the four quarters before and after the entry quarter (the quarter
of the AfD's first sitting, left out), for all parties and for the six established parties (CDU/CSU, SPD, Greens,
Die Linke, FDP, Freie Wähler). Also used in Section 3.2 (about 41,000 and 37,000 speeches).
"""
import pandas as pd

from common import save, state_speeches
from config import ESTABLISHED

ENGLISH = {"Sachsen": "Saxony", "Brandenburg": "Brandenburg", "Thüringen": "Thuringia", "Hamburg": "Hamburg", "Bremen": "Bremen",
           "Sachsen-Anhalt": "Saxony-Anhalt", "Baden-Württemberg": "Baden-Württemberg", "Rheinland-Pfalz": "Rhineland-Palatinate",
           "Mecklenburg-Vorpommern": "Mecklenburg-Western Pomerania", "Berlin": "Berlin", "Saarland": "Saarland",
           "Nordrhein-Westfalen": "North Rhine-Westphalia", "Schleswig-Holstein": "Schleswig-Holstein", "Niedersachsen": "Lower Saxony",
           "Bayern": "Bavaria", "Hessen": "Hesse"}
TIES = ["Sachsen-Anhalt", "Baden-Württemberg", "Rheinland-Pfalz", "Mecklenburg-Vorpommern", "Berlin", "Saarland",
        "Nordrhein-Westfalen", "Schleswig-Holstein"]   # order of the table within one entry quarter

d = state_speeches(["party", "state", "date", "event_quarter", "analysis_ok", "scored"])
entry = d[d.event_quarter.eq(0)].groupby("state").date.min().map(lambda t: str(pd.Period(t, freq="Q")))
sample = d[d.analysis_ok & d.scored & d.event_quarter.between(-4, 4) & d.event_quarter.ne(0)].copy()
sample["side"] = sample.event_quarter.gt(0).map({False: "Before", True: "After"})
established = sample[sample.party.isin(ESTABLISHED)]

table = pd.concat([pd.crosstab(sample.state, sample.side), pd.crosstab(established.state, established.side)], axis=1,
                  keys=["All parties", "Established parties"])
table = table.reindex(columns=["Before", "After"], level=1)
order = sorted(table.index, key=lambda s: (entry[s], TIES.index(s) if s in TIES else 0))
table = table.loc[order]
table.insert(0, "Entry quarter", entry[order].values)
table.loc["Total"] = ["", *table.iloc[:, 1:].sum()]
table.index = [ENGLISH.get(s, s) for s in table.index]
save(table.to_string(formatters={c: (lambda v: f"{v:,}" if v != "" else "") for c in table.columns[1:]}), "tab18_entry_sample_by_state.txt")
print(f"entry sample: {len(sample):,} speeches, {len(established):,} by the established parties")

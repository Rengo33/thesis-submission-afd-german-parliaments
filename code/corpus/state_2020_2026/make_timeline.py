"""Write spec/state_timeline_2020_2026.json in the format of state_timeline_2008_2019.json.

   python3 make_timeline.py <terms.csv> <out.json>

Elections and governments are typed in below; first sittings come from the downloaded protocols (terms.csv: the date of
sitting 1 of each term). Each entry carries a verified flag; the sources field of the output says what it means.
"""
import json, sys
import pandas as pd

# state: elections (date, early, afd_seats, term the election opens, verified), governments (from, head, parties, verified)
E = lambda date, term, afd, early=False, v=False, note="": dict(date=date, term=term, afd_seats=afd, early=early, verified=v, **({"note": note} if note else {}))
G = lambda frm, head, parties, v=False, note="": dict(**{"from": frm}, head=head, parties=parties, verified=v, **({"note": note} if note else {}))
S = {
 "Baden-Württemberg": ([E("2021-03-14", 17, 17), E("2026-03-08", 18, 35, v=True, note="preliminary official result: Greens 56, CDU 56, AfD 35, SPD 10 of 157 seats")],
                       [G("2016-05-12", "Kretschmann", ["GRUENE", "CDU"]), G("2021-05-12", "Kretschmann", ["GRUENE", "CDU"]), G("2026-05-13", "Özdemir", ["GRUENE", "CDU"], v=True)]),
 "Bayern": ([E("2023-10-08", 19, 32)], [G("2018-11-12", "Söder", ["CSU", "FW"]), G("2023-10-31", "Söder", ["CSU", "FW"])]),
 "Berlin": ([E("2021-09-26", 19, 13), E("2023-02-12", 19, 17, early=True, note="repeat election ordered by the constitutional court; same term 19"),
             E("2026-09-20", 20, None, v=True, note="Die Linke strongest party; AfD 16.3 percent; seat numbers not found")],
            [G("2016-12-08", "Müller", ["SPD", "LINKE", "GRUENE"]), G("2021-12-21", "Giffey", ["SPD", "GRUENE", "LINKE"]), G("2023-04-27", "Wegner", ["CDU", "SPD"]),
             ]),
 "Brandenburg": ([E("2024-09-22", 8, 30)],
                 [G("2019-11-20", "Woidke", ["SPD", "CDU", "GRUENE"]), G("2024-12-11", "Woidke", ["SPD", "BSW"]),
                  G("2026-01-06", "Woidke", ["SPD"], v=True, note="SPD ends the coalition with BSW; minority government, the three former BSW ministers stay in office without party"),
                  G("2026-03-18", "Woidke", ["SPD", "CDU"], v=True)]),
 "Bremen": ([E("2023-05-14", 21, 0, note="AfD not admitted to the election")], [G("2019-08-15", "Bovenschulte", ["SPD", "GRUENE", "LINKE"]), G("2023-07-05", "Bovenschulte", ["SPD", "GRUENE", "LINKE"])]),
 "Hamburg": ([E("2020-02-23", 22, 7), E("2025-03-02", 23, 10)], [G("2018-03-28", "Tschentscher", ["SPD", "GRUENE"]), G("2020-06-10", "Tschentscher", ["SPD", "GRUENE"]), G("2025-05-07", "Tschentscher", ["SPD", "GRUENE"])]),
 "Hessen": ([E("2023-10-08", 21, 28)], [G("2019-01-18", "Bouffier", ["CDU", "GRUENE"]), G("2022-05-31", "Rhein", ["CDU", "GRUENE"]), G("2024-01-18", "Rhein", ["CDU", "SPD"])]),
 "Mecklenburg-Vorpommern": ([E("2021-09-26", 8, 14), E("2026-09-20", 9, 32, v=True, note="preliminary result: AfD 32, SPD 29, Linke 5, Greens 5 of 71 seats; CDU (4.9 percent) and BSW (4.8) not in the Landtag")],
                            [G("2017-07-04", "Schwesig", ["SPD", "CDU"]), G("2021-11-15", "Schwesig", ["SPD", "LINKE"]), G("2026-11-16", "Schwesig", ["SPD", "LINKE", "GRUENE"], v=True)]),
 "Niedersachsen": ([E("2022-10-09", 19, 18)], [G("2017-11-22", "Weil", ["SPD", "CDU"]), G("2022-11-08", "Weil", ["SPD", "GRUENE"]), G("2025-05-20", "Lies", ["SPD", "GRUENE"])]),
 "Nordrhein-Westfalen": ([E("2022-05-15", 18, 12)], [G("2017-06-27", "Laschet", ["CDU", "FDP"]), G("2021-10-27", "Wüst", ["CDU", "FDP"]), G("2022-06-28", "Wüst", ["CDU", "GRUENE"])]),
 "Rheinland-Pfalz": ([E("2021-03-14", 18, 9), E("2026-03-22", 19, 24, v=True, note="AfD seats from a preliminary count; CDU, SPD, AfD and Greens in the Landtag; FDP, Linke and Freie Wähler below five percent")],
                     [G("2016-05-18", "Dreyer", ["SPD", "FDP", "GRUENE"]), G("2021-05-18", "Dreyer", ["SPD", "GRUENE", "FDP"]), G("2024-07-10", "Schweitzer", ["SPD", "GRUENE", "FDP"]),
                      G("2026-05-18", "Schnieder", ["CDU", "SPD"], v=True)]),
 "Saarland": ([E("2022-03-27", 17, 3)], [G("2018-03-01", "Hans", ["CDU", "SPD"]), G("2022-04-25", "Rehlinger", ["SPD"])]),
 "Sachsen": ([E("2024-09-01", 8, 40)], [G("2019-12-20", "Kretschmer", ["CDU", "GRUENE", "SPD"]), G("2024-12-18", "Kretschmer", ["CDU", "SPD"], note="minority government")]),
 "Sachsen-Anhalt": ([E("2021-06-06", 8, 23), E("2026-09-06", 9, 39, v=True, note="preliminary result: AfD 43.8 percent, 39 of 83 seats")],
                    [G("2016-04-25", "Haseloff", ["CDU", "SPD", "GRUENE"]), G("2021-09-16", "Haseloff", ["CDU", "SPD", "FDP"]),
                     G("2026-01-28", "Schulze", ["CDU", "SPD", "FDP"], v=True, note="elected in January 2026 after Haseloff resigned (day from the model's knowledge); in office as caretaker after the election of 6 Sep 2026, no new government by late Nov 2026")]),
 "Schleswig-Holstein": ([E("2022-05-08", 20, 0, note="AfD below five percent: leaves the Landtag")], [G("2017-06-28", "Günther", ["CDU", "GRUENE", "FDP"]), G("2022-06-29", "Günther", ["CDU", "GRUENE"])]),
 "Thüringen": ([E("2024-09-01", 8, 32)], [G("2020-03-04", "Ramelow", ["LINKE", "SPD", "GRUENE"], note="minority government"), G("2024-12-12", "Voigt", ["CDU", "BSW", "SPD"])]),
}
NOTE_BERLIN = "After the election of 20 Sep 2026 Linke, Greens and SPD negotiate a coalition (talks started 2 Nov 2026); the Wegner senate stays in office until a new one is elected."

t = pd.read_csv(sys.argv[1]); states = []
for st, (el, gov) in S.items():
    terms = []
    for e in el:
        if any(x["election"] == e["date"] for x in terms): continue
        g = t[(t.state == st) & (t.term == e["term"]) & (t.first_session == 1)]
        if e.get("early") and st == "Berlin": continue                      # repeat election: no new term
        terms.append(dict(election=e["date"], term=e["term"], first_sitting=g.first_date.iloc[0] if len(g) else None,
                          first_sitting_basis="protocol of sitting 1" if len(g) else "missing: sitting 1 not downloaded"))
    row = dict(state=st, elections=el, terms=terms, governments=gov)
    if st == "Berlin": row["note"] = NOTE_BERLIN
    states.append(row)
out = dict(version="2026-12-01",
           scope="Landtag elections, legislative-term starts and state governments, 16 German states, 2020 to November 2026. Extension of state_timeline_2008_2019.json "
                 "in the same format; the government in office on 1 April 2020 is repeated as the first entry of each state.",
           sources="Entries with verified=true were checked by web search on 1 Dec 2026 (state government and Landtag press pages, bpb, ZDF, wahlrecht.de). "
                   "Entries with verified=false come from the model's own knowledge (election dates, AfD seats, heads of government, coalition parties, dates of taking office) "
                   "and still need a source before they are cited. Seat numbers of the 2026 elections are preliminary results. first_sitting is read from the protocol of sitting 1.",
           fields=dict(elections="date, term the election opens, afd_seats (seats won; null = not found), early", terms="election, term, first_sitting",
                       governments="from (head elected or cabinet sworn in), head, parties (first = party of the head)"),
           states=states)
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
n = sum(len(s["elections"]) + len(s["governments"]) for s in states); v = sum(x["verified"] for s in states for x in s["elections"] + s["governments"])
print("states", len(states), "| entries", n, "| verified by search", v, "| first sittings missing:", [(s["state"], x["term"]) for s in states for x in s["terms"] if not x["first_sitting"]])

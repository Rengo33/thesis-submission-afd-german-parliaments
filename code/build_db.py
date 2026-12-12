"""Scored tables -> one SQLite database that every Chapter 4 script reads (no speech text).

    python3 code/build_db.py            reads THESIS_DATA/{state,federal}/, writes THESIS_OUT/analysis.sqlite

Applies the cutoffs of Section 3.4 (config.py): criticism = one of the six forms >= 0.5, hostile tone >= 0.45, personal
criticism >= 0.55, clear left-right position >= 0.9, clear immigration position >= 0.7. Government parties come from the
coalition timelines in spec/.
"""
import bisect, json, sqlite3, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (AFD_LEFT as AFD_OUT, CUT_CRITICISM as C_CRIT, CUT_DEMOCRATIC_BOUNDARY, CUT_HOSTILE as C_HOST,
                    CUT_IMMIGRATION as C_IMM, CUT_LEFT_RIGHT, CUT_PERSONAL as C_PERS, CUT_PRAISE, DATA, DB as OUT, EAST,
                    ESTABLISHED as EST, FORMS, FOUR, SPEC)

CRIT = FORMS + ["delegitimisation"]      # all seven are stored as single forms; the measure uses the six FORMS
OUT.parent.mkdir(parents=True, exist_ok=True)

gov = {"Bundestag": [("2005-11-22", {"CDU", "SPD"}), ("2009-10-28", {"CDU", "FDP"}), ("2013-12-17", {"CDU", "SPD"}),
                     ("2021-12-08", {"SPD", "GRUENE", "FDP"}), ("2024-11-07", {"SPD", "GRUENE"}), ("2025-05-06", {"CDU", "SPD"})]}
for f in ("state_timeline_2008_2019.json", "state_timeline_2020_2026.json"):
    for s in json.loads((SPEC / f).read_text())["states"]:
        gov.setdefault(s["state"], []).extend((g["from"], {"CDU" if p == "CSU" else p for p in g["parties"]}) for g in s["governments"])
gov = {k: sorted(v, key=lambda g: g[0]) for k, v in gov.items()}


def cabinet(state, date):
    g = gov[state]; i = bisect.bisect_right([x[0] for x in g], date) - 1
    return g[max(i, 0)][1]


true = lambda c: c if c.dtype == bool else c.astype(str).str.lower().isin(["true", "1", "1.0"])
sp, pr = [], []
for chamber, folder in (("landtag", "state"), ("bundestag", "federal")):
    d = pd.read_csv(DATA / folder / "speech.csv.gz", low_memory=False); p = pd.read_csv(DATA / folder / "pair.csv.gz", low_memory=False)
    d = d[true(d.scored) & ~true(d.robust_short_50_99)]
    if chamber == "landtag":
        d = d[true(d.analysis_ok)]                                             # MPs only, 100 words or more
    else:
        d = d[true(d.main_sample) & d.role.eq("mp")].assign(state="Bundestag", corpus=lambda x: x.run)
    d["chamber"] = chamber; sp.append(d); pr.append(p[p.speech_id.isin(d.speech_id)])
S = pd.concat(sp, ignore_index=True); P = pd.concat(pr, ignore_index=True)
S["date"] = S.date.astype(str).str[:10]; S["year"] = S.date.str[:4].astype(int); S["quarter"] = (S.date.str[5:7].astype(int) + 2) // 3
S["event_quarter"] = pd.to_numeric(S.event_quarter, errors="coerce")
S["afd_seated"] = (S.event_quarter > 0).astype(int)
for s, d0 in AFD_OUT.items(): S.loc[S.state.eq(s) & (S.date >= d0), "afd_seated"] = 0
S["east"] = S.state.isin(EAST).astype(int)
S["sid"] = np.arange(1, len(S) + 1)
cab = {k: cabinet(*k) for k in set(zip(S.state, S.date))}
S["in_gov"] = [int(p in cab[s, d]) for p, s, d in zip(S.party, S.state, S.date)]
S["lr_ok"] = (S.classifiable >= CUT_LEFT_RIGHT).astype(int); S["imm_pos_ok"] = (S.imm_ok >= C_IMM).astype(int); S["demcamp5"] = (S.demcamp >= CUT_DEMOCRATIC_BOUNDARY).astype(int)

P = P.drop(columns=[c for c in P.columns if c in ("state", "date", "party", "role", "event_quarter", "word_count", "corpus", "window", "phase")])
P = P.merge(S[["speech_id", "sid", "chamber", "state", "date", "year", "quarter", "event_quarter", "afd_seated", "east", "party", "in_gov", "topic", "corpus"]], on="speech_id")
P = P[P.party != P.target].copy()
P["target_in_gov"] = [int(t in cab[s, d]) for t, s, d in zip(P.target, P.state, P.date)]
P["crit"] = (P[FORMS].max(axis=1) >= C_CRIT).astype(int); P["hostile"] = (P.tone2 >= C_HOST).astype(int); P["personal"] = (P.sharp2 >= C_PERS).astype(int)
P["praised"] = (P.praise >= CUT_PRAISE).astype(int)
for c in CRIT: P[c + "_f"] = (P[c] >= C_CRIT).astype(int)
four = P[P.party.isin(FOUR) & P.target.isin(FOUR)]; afd = P[P.target.eq("AfD")]
S["crit_four"] = S.sid.isin(four.sid[four.crit == 1]).astype(int); S["names_four"] = S.sid.isin(four.sid).astype(int)
S["hostile_four"] = S.sid.isin(four.sid[four.hostile == 1]).astype(int)
est = P[P.target.isin(EST + ["BSW"])]
for c in ("crit", "hostile"):
    S[c + "_other"] = S.sid.isin(P.sid[P[c] == 1]).astype(int)                 # any other party, AfD included; every speaker party
    S[c + "_nonafd"] = S.sid.isin(est.sid[est[c] == 1]).astype(int)            # any other party except the AfD
S["n_crit"] = S.sid.map(P[P.crit == 1].groupby("sid").size()).fillna(0).astype(int)
S["crit_afd"] = S.sid.isin(afd.sid[afd.crit == 1]).astype(int); S["names_afd"] = S.sid.isin(afd.sid).astype(int)
sc = ["sid", "speech_id", "speaker", "chamber", "state", "east", "date", "year", "quarter", "event_quarter", "afd_seated", "corpus", "party", "in_gov", "word_count", "topic",
      "lr", "lr_ok", "imm", "imm_pos_ok", "govcrit", "demcamp5", "crit_other", "hostile_other", "crit_nonafd", "hostile_nonafd", "n_crit", "names_four", "crit_four", "hostile_four", "names_afd", "crit_afd"]
pc = ["sid", "chamber", "state", "east", "date", "year", "quarter", "event_quarter", "afd_seated", "corpus", "party", "in_gov", "target", "target_in_gov", "topic",
      "crit", "hostile", "personal", "praised", *[c + "_f" for c in CRIT], "tone", "valence", "sharp"]
TMP = OUT.with_suffix(".tmp"); TMP.unlink(missing_ok=True); con = sqlite3.connect(TMP)
S[sc].round(3).to_sql("speech", con, index=False, chunksize=50000); P[pc].round(3).to_sql("pair", con, index=False, chunksize=50000)
for q in ("CREATE UNIQUE INDEX s1 ON speech(sid)", "CREATE INDEX s2 ON speech(chamber,state,year)", "CREATE INDEX p1 ON pair(sid)", "CREATE INDEX p2 ON pair(chamber,target,party)", "ANALYZE"): con.execute(q)
con.commit(); con.close(); TMP.replace(OUT)                 # replaced in one step, so readers never see a half-written file
print("speech", len(S), S.groupby("chamber").size().to_dict(), "| pair", len(P), P.groupby("chamber").size().to_dict(), "|", round(OUT.stat().st_size / 1e6), "MB")
print("entry quarter 0 speeches:", int((S.event_quarter == 0).sum()), "| missing event_quarter:", int(S.event_quarter.isna().sum()))
print("share of speeches by government-party MPs:", S.groupby("chamber").in_gov.mean().round(2).to_dict())

#!/bin/bash
# Checks of the corpus from April 2020, run after build.sh: window and term columns set, StateParl check to December 2023
# (final_check.py, sp_match.py), flagged speeches (party differs, mixed speakers, short match) with the StateParl speaker
# runs (sp_runs.py) and the PDF lines at each break (pdf_breaks.py), row audit (audit_rows.py).
set -e
R=${EXT_DIR:?set EXT_DIR to the working folder}; SP=${STATEPARL_DIR:?set STATEPARL_DIR to the StateParl files}
HERE="$(cd "$(dirname "$0")" && pwd)"; cd $R
D=${THESIS_WORK:-$HOME/thesis-data}/corpus_ext_2020_2026_v8
python3 - <<PY
import pandas as pd, os
D = "$D/"; d = pd.read_csv(D + "speeches.csv.gz", low_memory=False)
assert (d.window == "did").all() and d.date.min() >= "2020-04-01"
d["window"] = "extension"; d["term"] = d.Period - (d.state == "Bayern")
cols = [c for c in d.columns if c != "text"] + ["text"]
d[cols].to_csv(D + "speeches_tmp.csv.gz", index=False); os.replace(D + "speeches_tmp.csv.gz", D + "speeches.csv.gz"); print("columns set", len(d))
PY
cd "$HERE/../checks"
python3 -u final_check.py $D $SP/protocols.csv $SP/party_words_2020_2023.csv $R/sp_sample_v8.csv 2020-04-01 2023-12-31 > $R/final_check_v8.txt 2>&1
python3 -u sp_match.py $R/sp_sample_v8.csv $SP/paragraphs_2020_2023.csv.gz $R/sp_result_v8.csv > $R/sp_match_v8.log 2>&1
cd $R
python3 - <<PY
import pandas as pd
r = pd.read_csv("sp_result_v8.csv"); m = r[r.status == "matched"].copy()
SPM = {"cdu": "CDU", "csu": "CDU", "spd": "SPD", "grn": "GRUENE", "lin": "LINKE", "fdp": "FDP", "afd": "AfD", "frw": "FW"}
m["sp_party"] = m.sp_aff.map(SPM).fillna(m.sp_aff); m["party_diff"] = m.sp_party != m.party; m["mixed"] = m.share_other_speaker > 0.10; m["short"] = (m.recall < 0.80) & (m.state != "Baden-Württemberg")
f = m[m.party_diff | m.mixed | m.short]; f.to_csv("flags_v8.csv", index=False); open("flags_v8_ids.txt", "w").write(" ".join(f.speech_id))
print("matched", len(m), "party_diff", int(m.party_diff.sum()), "mixed", int(m.mixed.sum()), "either", int((m.party_diff | m.mixed).sum()), "short outside BW", int(m.short.sum()))
PY
cd "$HERE/../checks" && python3 sp_runs.py $R/sp_sample_v8.csv $SP/paragraphs_2020_2023.csv.gz $(cat $R/flags_v8_ids.txt) > $R/sp_runs_v8.txt 2>&1
cd $R && python3 "$HERE/pdf_breaks.py" sp_sample_v8.csv flags_v8.csv sp_runs_v8.txt > pdf_breaks_v8.txt 2>&1
python3 "$HERE/../checks/audit_rows.py" "$HERE/../data/rebuilt" audit_ext_v8 > audit_ext_v8.log 2>&1
echo AFTER V8 DONE

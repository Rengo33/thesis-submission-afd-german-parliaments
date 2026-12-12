"""Corpus to March 2020, step 3: government members, robust sample, comparison with the first build, scoring input.

  python3 3_finish.py <first build dir> <corpus_clean_v5_3_mps dir> <out dir> <apply_cabinet_roster.py>
  (needs corpus_clean_v5_3_mps from 2_build.sh; the roster script finds its speaker list at
  ../data/cabinet_roster/speakers.csv relative to itself)

1. Runs the given cabinet roster script with its speaker list on the reparsed corpus: role and party of government members.
2. robust_short_50_99 is taken over from the first build by speech_id, so the 50-99-word sample is not drawn again. Sachsen
   turns whose text changed lose the flag (their earlier text was scored and stays out).
3. Comparison with the first build per state (comparison_v5_2.csv): how many scored turns keep their text (same
   speech_id), how many are new.
4. Scoring input jev_input_full_v5_3.csv.gz (same columns as the first build's input), with the count of turns whose
   speech_id is not in the first build's scoring set (the turns still to score).
"""
import os, subprocess, sys
import numpy as np, pandas as pd
A, MPS, B = [os.path.expanduser(x).rstrip("/") + "/" for x in sys.argv[1:4]]
APPLY = sys.argv[4]
subprocess.run(["python3", APPLY, MPS, B], check=True)
meta = lambda p: [c for c in pd.read_csv(p + "speeches.csv.gz", nrows=0).columns if c != "text"]
# The first build without its text is enough (meta_v5_2.csv.gz if present; the full file is 0.5 GB)
a = (pd.read_csv(A + "meta_v5_2.csv.gz", low_memory=False) if os.path.exists(A + "meta_v5_2.csv.gz")
     else pd.read_csv(A + "speeches.csv.gz", usecols=meta(A), low_memory=False))
b = pd.read_csv(B + "speeches.csv.gz", low_memory=False)
# Unchanged states: the flag row by row (some turns share a speech_id because their text is identical). Sachsen: by speech_id,
# first occurrence only.
b["robust_short_50_99"] = False
for st in sorted(set(a.state)):
    ia, ib = a.index[a.state == st], b.index[b.state == st]
    if st != "Sachsen" and len(ia) == len(ib) and (a.speech_id.values[ia] == b.speech_id.values[ib]).all():
        b.loc[ib, "robust_short_50_99"] = a.robust_short_50_99.values[ia]
    else:
        ks = set(a.speech_id[ia][a.robust_short_50_99.values[ia]]); sel = b.loc[ib].speech_id.isin(ks) & ~b.loc[ib].speech_id.duplicated()
        b.loc[ib[sel.values], "robust_short_50_99"] = True
keep = set(a.speech_id[a.robust_short_50_99])
print("robust_short_50_99 kept:", int(b.robust_short_50_99.sum()), "of", len(keep), "| lost (Sachsen text changed):", len(keep) - int(b.robust_short_50_99.sum()))
cols = [c for c in b.columns if c != "text"] + ["text"]; b[cols].to_csv(B + "speeches.csv.gz", index=False)

print("== comparison with v5.2 per state (scoring set = analysis_ok_incl_gov | robust_short_50_99)")
COMP = ["speech_id", "party", "role", "word_count", "window", "event_quarter", "analysis_ok", "analysis_ok_incl_gov", "robust_short_50_99"]
inc = lambda d: d[d.analysis_ok_incl_gov | d.robust_short_50_99]
rows = []
for st in sorted(set(a.state) | set(b.state)):
    x, y = a[a.state == st][COMP].reset_index(drop=True), b[b.state == st][COMP].reset_index(drop=True)
    same = len(x) == len(y) and all((x[c].astype(str).values == y[c].astype(str).values).all() for c in COMP)
    ia, ib = inc(x), inc(y); new = ib[~ib.speech_id.isin(ia.speech_id)]
    rows.append(dict(state=st, identical=same, turns_v52=len(x), turns_v53=len(y), scored_v52=len(ia), scored_v53=len(ib),
                     kept=len(set(ia.speech_id) & set(ib.speech_id)), new=len(new), new_did=int((new.window == "did").sum()),
                     dropped=len(set(ia.speech_id) - set(ib.speech_id)), words_v52=int(ia.word_count.sum()), words_v53=int(ib.word_count.sum())))
R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv(B + "comparison_v5_2.csv", index=False)

sel = (b.analysis_ok_incl_gov | b.robust_short_50_99).values
k = ["speech_id", "text", "party", "state", "date", "event_quarter", "word_count", "role", "window", "analysis_ok", "analysis_ok_incl_gov",
     "analysis_ok_300", "analysis_ok_incl_gov_300", "robust_short_50_99"]
m = b.loc[sel, k].reset_index(drop=True)
m["phase"] = np.where(m.window.eq("benchmark"), "benchmark", np.where(m.event_quarter > 0, "post", "pre"))
assert m.speech_id.is_unique and m.text.notna().all()
m.to_csv(B + "jev_input_full_v5_3.csv.gz", index=False)
print("scoring input v5.3:", len(m), "| new to score:", int((~m.speech_id.isin(set(a.speech_id[a.analysis_ok_incl_gov | a.robust_short_50_99]))).sum()))

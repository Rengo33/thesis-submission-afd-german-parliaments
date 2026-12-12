"""State parliaments 2009-2026 with scores: the corpus to March 2020 and the corpus from April 2020, in one table.

    python3 merge_state.py <work dir> <run dir 2009-2020> <run dir 2020-2026>

Every speech of the two scoring inputs gets one row; scored is False where the model gave no answer. The column corpus is
v5_3 (to March 2020) or ext_v8_1 (from April 2020). Inputs: the two scoring inputs (corpus_clean_v5_3/jev_input_full_v5_3.csv.gz, corpus_ext_2020_2026_v8_1/jev_input_ext.csv.gz
in <work dir>) and the parsed answers of the two runs (<run dir>/analysis/v5_3_*.pkl from combine_state_2009_2020.py,
<run dir>/analysis/ext_*.pkl from parse_answers.py). Writes <work dir>/landtag_2009_2026_scored/{speech,pair}.csv.gz.
"""
import os
import sys

import pandas as pd

WORK, OLD_RUN, EXT_RUN = sys.argv[1:4]
OUT = os.path.join(WORK, "landtag_2009_2026_scored")
SOURCES = {"v5_3": (os.path.join(WORK, "corpus_clean_v5_3/jev_input_full_v5_3.csv.gz"), os.path.join(OLD_RUN, "analysis/v5_3_")),
           "ext_v8_1": (os.path.join(WORK, "corpus_ext_2020_2026_v8_1/jev_input_ext.csv.gz"), os.path.join(EXT_RUN, "analysis/ext_"))}

meta, speeches, pairs = [], [], []
for name, (scoring_input, answers) in SOURCES.items():
    meta.append(pd.read_csv(scoring_input, usecols=lambda c: c != "text").assign(corpus=name))
    speeches.append(pd.read_pickle(answers + "speech.pkl"))
    pairs.append(pd.read_pickle(answers + "pair.pkl"))
m = pd.concat(meta, ignore_index=True)
s = pd.concat(speeches, ignore_index=True).drop(columns="run", errors="ignore")
p = pd.concat(pairs, ignore_index=True).drop(columns="run", errors="ignore")
assert m.speech_id.is_unique and s.speech_id.is_unique
assert set(s.speech_id) <= set(m.speech_id) and set(p.speech_id) <= set(s.speech_id)

S = m.merge(s, on="speech_id", how="left")
S["scored"] = S.lr.notna()
P = p.merge(m[["speech_id", "corpus", "state", "date", "party", "role", "window", "phase", "event_quarter", "word_count",
               "analysis_ok", "analysis_ok_incl_gov", "robust_short_50_99"]], on="speech_id")
assert len(P) == len(p)
os.makedirs(OUT, exist_ok=True)
S.to_csv(os.path.join(OUT, "speech.csv.gz"), index=False)
P.to_csv(os.path.join(OUT, "pair.csv.gz"), index=False)
print("speeches", len(S), "scored", int(S.scored.sum()), S.groupby("corpus").scored.agg(["size", "sum"]).to_dict("index"))
print("not scored:", S[~S.scored][["speech_id", "corpus", "state", "word_count"]].to_dict("records"))
print("pairs", len(P), P.groupby("corpus").size().to_dict())

"""Federal parliament 2009-2026 with scores: the window run and the run on the rest of the period, in one table.

    python3 merge_federal.py <corpus dir> <window run answers prefix> <full run answers prefix> <out dir>

The window run (questions v6.10 federal, hash 1f0549c119e3) scores the window 22 October 2013 to 2019; the other run
(v6.11 federal, hash 4ba6a5d2f396, BSW added as a target) scores the rest of 2009-2026. Speeches scored in both keep the
answer of the second. Scoring set: main_sample | robust_short_50_99 of the corpus (<corpus dir>/speeches.csv.gz, from
build_corpus.py). Answers: <prefix>_speech.pkl and <prefix>_pair.pkl from parse_answers.py. Writes
<out dir>/{speech,pair}.csv.gz, with run = v6_10_nov (window run) or v6_11_dec (other run).
"""
import os
import sys

import pandas as pd

CORPUS, WINDOW_RUN, FULL_RUN, OUT = sys.argv[1:5]
columns = [c for c in pd.read_csv(os.path.join(CORPUS, "speeches.csv.gz"), nrows=0).columns if c != "text"]
m = pd.read_csv(os.path.join(CORPUS, "speeches.csv.gz"), usecols=columns, low_memory=False)
m = m[m.main_sample.astype(bool) | m.robust_short_50_99.astype(bool)].copy()
new_s = pd.read_pickle(FULL_RUN + "_speech.pkl")
new_p = pd.read_pickle(FULL_RUN + "_pair.pkl")
old_s = pd.read_pickle(WINDOW_RUN + "_speech.pkl")
old_p = pd.read_pickle(WINDOW_RUN + "_pair.pkl")
ids = set(m.speech_id)
print("scoring set", len(m), "| new run", len(new_s), "| old run", len(old_s), "in set", old_s.speech_id.isin(ids).sum())
old_s = old_s[old_s.speech_id.isin(ids) & ~old_s.speech_id.isin(set(new_s.speech_id))]
old_p = old_p[old_p.speech_id.isin(set(old_s.speech_id))]
S = pd.concat([old_s.assign(run="v6_10_nov"), new_s.assign(run="v6_11_dec")], ignore_index=True)
P = pd.concat([old_p, new_p], ignore_index=True)
assert S.speech_id.is_unique

s = m.merge(S, on="speech_id", how="left")
s["scored"] = s.lr.notna()
keep = ["speech_id", "wp", "date", "party", "role", "government", "main_sample", "robust_short_50_99", "event_quarter", "word_count"]
p = P.merge(m[keep], on="speech_id")
assert len(p) == len(P)
os.makedirs(OUT, exist_ok=True)
s.to_csv(os.path.join(OUT, "speech.csv.gz"), index=False)
p.to_csv(os.path.join(OUT, "pair.csv.gz"), index=False)
print("speeches", len(s), "scored", int(s.scored.sum()), "| by run", s.run.value_counts(dropna=False).to_dict(), "| pairs", len(p))

"""Scoring input of the state corpus to March 2020, first parse of the records.

    python3 make_input_state_2009_2020.py <corpus dir>

Reads <corpus dir>/speeches.csv.gz and writes <corpus dir>/jev_input_full_v5_2.csv.gz: the speech text, the columns in
KEEP and a phase (benchmark, or pre or post the AfD's entry). Scoring set: analysis_ok_incl_gov | robust_short_50_99
(speeches of 100+ words by members of parliament and government members with a party, plus the sample of 50 to 99
words). The re-parse of the records has its own inputs, written by code/corpus/state_2009_2020/3_finish.py and
4_patch.py; run_state_2009_2020.sh scores both.
"""
import os
import sys

import numpy as np
import pandas as pd

CORPUS = os.path.join(sys.argv[1], "speeches.csv.gz")
KEEP = ["speech_id", "party", "state", "date", "event_quarter", "word_count", "role", "window", "analysis_ok", "analysis_ok_incl_gov",
        "analysis_ok_300", "analysis_ok_incl_gov_300", "robust_short_50_99"]

columns = [c for c in pd.read_csv(CORPUS, nrows=0).columns if c != "text"]
corpus = pd.read_csv(CORPUS, usecols=columns, low_memory=False)
selected = (corpus.analysis_ok_incl_gov | corpus.robust_short_50_99).values
m = corpus.loc[selected, KEEP].reset_index(drop=True)
m["phase"] = np.where(m.window.eq("benchmark"), "benchmark", np.where(m.event_quarter > 0, "post", "pre"))
texts = []
offset = 0
for chunk in pd.read_csv(CORPUS, usecols=["text"], chunksize=50000):
    texts.extend(chunk.text.values[selected[offset:offset + len(chunk)]].tolist())
    offset += len(chunk)
m.insert(1, "text", texts)
assert m.speech_id.is_unique and m.text.notna().all()
m.to_csv(os.path.join(sys.argv[1], "jev_input_full_v5_2.csv.gz"), index=False)
print("scoring input:", len(m), "| role:", m.role.value_counts().to_dict(), "| window:", m.window.value_counts().to_dict())

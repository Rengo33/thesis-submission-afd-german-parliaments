"""Answers for the state corpus to March 2020: the first run, plus the second run on the speeches whose text changed.

    python3 combine_state_2009_2020.py <first run dir> <second run dir> <scoring input of the re-parse>

The first run scores every speech of the first parse; the second scores the speeches whose text changed in the
re-parse, with the same runner, questions (hash b19a04b20493) and model. A speech whose text is unchanged keeps its
speech_id (a hash of the text) and its answer from the first run; a speech scored in the second run takes that answer.
Only speeches of the re-parse's scoring input (jev_input_full_v5_3.csv.gz) are kept. Prints the question hashes of both
runs and the speeches of the scoring input that have no answer.

Reads <first run dir>/analysis/full_{speech,pair}.pkl and <second run dir>/analysis/new_{speech,pair}.pkl
(parse_answers.py); writes <second run dir>/analysis/v5_3_{speech,pair}.pkl, with run = v5_2 (first run) or v5_3_new
(second run).
"""
import os
import sys

import pandas as pd

OLD_RUN, NEW_RUN, SCORING_INPUT = sys.argv[1:4]
scoring_set = pd.read_csv(SCORING_INPUT, usecols=["speech_id", "state", "party", "word_count"])
ids = set(scoring_set.speech_id)

rescored = None
for table in ("speech", "pair"):
    new = pd.read_pickle(os.path.join(NEW_RUN, f"analysis/new_{table}.pkl"))
    old = pd.read_pickle(os.path.join(OLD_RUN, f"analysis/full_{table}.pkl"))
    if table == "speech":
        print("question hash new", new.qhash.unique().tolist(), "| v5.2", old.qhash.unique().tolist())
        rescored = set(new.speech_id)
    old = old[old.speech_id.isin(ids) & ~old.speech_id.isin(rescored)]
    combined = pd.concat([old.assign(run="v5_2"), new[new.speech_id.isin(ids)].assign(run="v5_3_new")], ignore_index=True)
    combined.to_pickle(os.path.join(NEW_RUN, f"analysis/v5_3_{table}.pkl"))
    print(table, "rows", len(combined), combined.run.value_counts().to_dict())
    if table == "speech":
        missing = scoring_set[~scoring_set.speech_id.isin(set(combined.speech_id))]
        print("scoring set", len(scoring_set), "| unique", combined.speech_id.is_unique, "| not scored", len(missing),
              missing.groupby("state").size().to_dict())

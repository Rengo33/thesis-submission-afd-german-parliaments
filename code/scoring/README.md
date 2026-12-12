# Scoring the speeches (Section 3.3)

These scripts put the questions of `spec/` to the decision model (Jev, TypeSafe, model `jev-1.14.0`, endpoint
`https://api.typesafe.ai/v1/systemone`) and turn the answers into the scored tables of the deposit. They cannot be rerun
from the deposit: they need the speech text (scoring inputs from `code/corpus/`) and an API key in `TYPESAFE_API_KEY`.

## Files

```
runner/extract.py              one request per speech, resumable (a stop loses nothing, the same command resumes)
runner/config.py               request groups and question compilation used by extract.py
make_input_state_2009_2020.py  scoring input of the state corpus to March 2020
make_input_state_2020_2026.py  scoring input of the state corpus from April 2020
run_state_2009_2020.sh         scores the state corpus to March 2020
run_state_2020_2026.sh         scores the state corpus from April 2020
run_federal.sh                 scores the federal corpus 2009-2026
parse_answers.py               raw answers (jsonl) -> <prefix>_speech.pkl and <prefix>_pair.pkl
combine_state_2009_2020.py     combines the two runs on the state corpus to March 2020
merge_state.py                 -> landtag_2009_2026_scored/{speech,pair}.csv.gz
merge_federal.py               -> bundestag_2009_2026_scored/{speech,pair}.csv.gz
```

## Order

State parliaments:

1. Scoring inputs. `make_input_state_2009_2020.py <corpus dir>` writes `jev_input_full_v5_2.csv.gz` from the first
   parse of the records. The re-parse writes its own inputs, `jev_input_full_v5_3.csv.gz` (all speeches) and
   `jev_input_new_v5_3.csv.gz` (speeches not in the first input, because their text changed), with `code/corpus/state_2009_2020/3_finish.py` and
   `4_patch.py`. `make_input_state_2020_2026.py <corpus dir>` writes `jev_input_ext.csv.gz` for April 2020 to
   November 2026.
2. `run_state_2009_2020.sh <first parse dir> <re-parse dir> <run dir>`, questions `spec/questions_v6_10_state.json`
   (question hash b19a04b20493). The first run scores every speech of the first parse; the second scores only the
   speeches whose text changed in the re-parse. A speech id is a hash of the text, so an unchanged speech keeps its id
   and its answer from the first run. The script ends with `parse_answers.py` and `combine_state_2009_2020.py`.
3. `run_state_2020_2026.sh <corpus dir> <run dir>`, questions `spec/questions_v6_11_state.json` (hash 9a9ced1c6886;
   the v6.10 questions unchanged, the BSW added as a named party).
4. `merge_state.py <work dir> <run dir 2009-2020> <run dir 2020-2026>`: 458,438 speeches. Speeches longer than the
   model's limit of 32k tokens have no answers and are marked `scored = False`.

Federal parliament:

5. `run_federal.sh <window input> <federal corpus dir> <run dir> <out dir>`: one run on the window 22 October 2013 to
   2019 (questions `spec/questions_v6_10_federal.json`, hash 1f0549c119e3) and one on the rest of 2009-2026
   (`spec/questions_v6_11_federal.json`, hash 4ba6a5d2f396), then `parse_answers.py` and `merge_federal.py`: 113,657
   speeches. A speech in both runs keeps the answer of the second.
   In the window, the 684 speeches whose text changes when the chair's remarks are cut (`code/corpus/federal/chair_text.py`)
   are scored with the same runner and questions on the cut text; these answers are the ones in the window answers.

The deposit is made from the two merged tables by `data/prepare_deposit.py` (names and interjection text removed).

#!/bin/sh
# Federal parliament, two runs:
#   1. The window 22 October 2013 to 2019 (bt_input_v6_10.csv from code/corpus/federal/prepare_window_2013_2019.py),
#      questions v6.10 federal.
#   2. The rest of 2009-2026 (scoring_input.csv from code/corpus/federal/build_corpus.py), questions v6.11 federal (BSW
#      added as a named party). The second pass retries calls that failed in the first.
# Then parse_answers.py on both runs and merge_federal.py.
# The API key comes from the environment (TYPESAFE_API_KEY).
#   sh run_federal.sh <window input csv> <federal corpus dir> <run dir> <out dir>
set -e
WINDOW=$1; CORPUS=$2; RUN=$3; OUT=$4
HERE="$(cd "$(dirname "$0")" && pwd)"
SPEC="$HERE/../../spec"
: "${TYPESAFE_API_KEY:?set TYPESAFE_API_KEY}"
mkdir -p "$RUN"
python3 "$HERE/runner/extract.py" --provider jev --model jev-1.14.0 --spec "$SPEC/questions_v6_10_federal.json" --workers 6 --speeches "$WINDOW" --out "$RUN/jev_bt_v6_10"
for pass in 1 2; do
  python3 "$HERE/runner/extract.py" --provider jev --model jev-1.14.0 --spec "$SPEC/questions_v6_11_federal.json" --workers 12 --speeches "$CORPUS/scoring_input.csv" --out "$RUN/jev_bt"
done
python3 "$HERE/parse_answers.py" "$RUN/analysis/bt_v6_10" "$RUN/jev_bt_v6_10/raw_responses.jsonl"
python3 "$HERE/parse_answers.py" "$RUN/analysis/bt" "$RUN/jev_bt/raw_responses.jsonl"
python3 "$HERE/merge_federal.py" "$CORPUS" "$RUN/analysis/bt_v6_10" "$RUN/analysis/bt" "$OUT"

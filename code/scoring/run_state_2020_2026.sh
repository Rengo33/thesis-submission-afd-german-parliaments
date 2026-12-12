#!/bin/sh
# State parliaments, April 2020 to November 2026: one run on every speech of the scoring set.
# Questions v6.11 = v6.10 unchanged plus the BSW as an eighth named party.
#   sh run_state_2020_2026.sh <corpus dir> <run dir>
# Input: jev_input_ext.csv.gz from make_input_state_2020_2026.py. Then parse_answers.py writes <run dir>/analysis/ext_*.pkl.
# The API key comes from the environment (TYPESAFE_API_KEY). The second pass retries calls that failed in the first.
set -e
EXT=$1; RUN=$2
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${TYPESAFE_API_KEY:?set TYPESAFE_API_KEY}"
mkdir -p "$RUN"
for pass in 1 2; do
  python3 "$HERE/runner/extract.py" --provider jev --spec "$HERE/../../spec/questions_v6_11_state.json" --model jev-1.14.0 --speeches "$EXT/jev_input_ext.csv.gz" --out "$RUN/jev_ext" --workers 12
done
python3 "$HERE/parse_answers.py" "$RUN/analysis/ext" "$RUN/jev_ext/raw_responses.jsonl"

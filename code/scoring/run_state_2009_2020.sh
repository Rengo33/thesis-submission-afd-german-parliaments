#!/bin/sh
# State parliaments, January 2009 to March 2020: two runs with the same runner, questions and model.
#   1. Every speech of the scoring set of the first parse (jev_input_full_v5_2.csv.gz from make_input_state_2009_2020.py).
#   2. Only the speeches whose text changed in the re-parse (jev_input_new_v5_3.csv.gz, written by
#      code/corpus/state_2009_2020/3_finish.py and 4_patch.py).
# Then: parse_answers.py on each run, combine_state_2009_2020.py.
#   sh run_state_2009_2020.sh <first parse corpus dir> <re-parse corpus dir> <run dir>
# The API key comes from the environment (TYPESAFE_API_KEY). A stop loses nothing: the same command resumes; the second
# pass retries calls that failed in the first.
set -e
V52=$1; V53=$2; RUN=$3
HERE="$(cd "$(dirname "$0")" && pwd)"
SPEC="$HERE/../../spec/questions_v6_10_state.json"
: "${TYPESAFE_API_KEY:?set TYPESAFE_API_KEY}"
mkdir -p "$RUN/v5_2" "$RUN/v5_3"
for pass in 1 2; do
  python3 "$HERE/runner/extract.py" --provider jev --spec "$SPEC" --model jev-1.14.0 --speeches "$V52/jev_input_full_v5_2.csv.gz" --out "$RUN/v5_2/jev_full" --workers 12
done
for pass in 1 2; do
  python3 "$HERE/runner/extract.py" --provider jev --spec "$SPEC" --model jev-1.14.0 --speeches "$V53/jev_input_new_v5_3.csv.gz" --out "$RUN/v5_3/jev_new" --workers 12
done
python3 "$HERE/parse_answers.py" "$RUN/v5_2/analysis/full" "$RUN/v5_2/jev_full/raw_responses.jsonl"
python3 "$HERE/parse_answers.py" "$RUN/v5_3/analysis/new" "$RUN/v5_3/jev_new/raw_responses.jsonl"
python3 "$HERE/combine_state_2009_2020.py" "$RUN/v5_2" "$RUN/v5_3" "$V53/jev_input_full_v5_3.csv.gz"

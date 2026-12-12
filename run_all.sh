#!/usr/bin/env bash
# Rebuild the analysis from the score deposit and compare it with the reference outputs.
set -euo pipefail
cd "$(dirname "$0")"
out="$(python3 -c 'from config import OUT; print(OUT)')"
mkdir -p "$out"
{
  python3 code/build_db.py
  for d in schematics ch3_data ch3_validation ch4_overview ch4_h1a ch4_h1b ch4_h2 ch4_brandmauer ch4_reactions ch4_further appendix_did appendix_bundestag; do
    for f in code/"$d"/*.py; do
      [ "$(basename "$f")" = common.py ] && continue
      echo "== $f"
      python3 "$f" > /dev/null
    done
  done
  python3 verify_outputs.py
} 2>&1 | tee "$out/run_all.log"

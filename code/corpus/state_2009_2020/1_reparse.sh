#!/bin/bash
# Corpus to March 2020, step 1: parse all 16 states (2009 to March 2020) again from the local PDFs, four states at a time
# (rebuild_window.py --reparse). After each state, interim_check.py compares the rows with the cache of the first build
# (cache_backup_v5_2: new names, names that are not names, shifts in word shares). --build continues with 2_build.sh.
# Logs: ~/thesis-data/reparse_logs/final_<state>.log and final_<state>_qc.log.
# PDFs: code/corpus/data/raw_protocols (a link to the local copy of the PDFs); a missing PDF is fetched from the Landtag site.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/../src"
L=~/thesis-data/reparse_logs; mkdir -p $L
BASE=~/thesis-data/cache_backup_v5_2
one() {
  st="$1"; L=~/thesis-data/reparse_logs
  python3 -u rebuild_window.py "$st" --reparse > "$L/final_$st.log" 2>&1 || { echo "FAIL reparse $st"; return 1; }
  echo "$st: $(tail -1 "$L/final_$st.log")"
  python3 -u "$HERE/interim_check.py" rows ../data/rebuilt/"$st".csv ~/thesis-data/cache_backup_v5_2/"$st".pkl --state "$st" \
    > "$L/final_${st}_qc.log" 2>&1 || echo "FAIL qc $st"
  grep -m5 WARN "$L/final_${st}_qc.log" | sed "s/^/  $st /" || true
}
export -f one; export HERE
ST="Baden-Württemberg Bayern Berlin Brandenburg Bremen Hamburg Hessen Mecklenburg-Vorpommern Niedersachsen Nordrhein-Westfalen Rheinland-Pfalz Saarland Sachsen Sachsen-Anhalt Schleswig-Holstein Thüringen"
printf '%s\n' $ST | xargs -P 4 -I{} bash -c 'one "$@"' _ {}
echo "REPARSE DONE"
[ "$1" = "--build" ] && bash "$HERE/2_build.sh"

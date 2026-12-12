#!/bin/bash
# Corpus from April 2020, run in EXT_DIR (no SpeakGer: SPEAKGER_DIR points to a stub): every downloaded protocol parsed
# (ext_rebuild.py build), cache and rebuild (validation_corpus_audit.py), cleaning (clean_corpus.py), government members
# (build_cabinet_roster.py candidates and match with state_timeline_2020_2026.json, apply_cabinet_roster.py).
# Output: corpus_ext_2020_2026_v8 under THESIS_WORK (default ~/thesis-data).
set -e
export SPEAKGER_DIR=${EXT_DIR:?}/speakger_stub
R=${EXT_DIR:?set EXT_DIR to the working folder}; cd "$(dirname "$0")/../src"
python3 -u ext_rebuild.py build > $R/rebuild_v8.log 2>&1
C=$R/cache; V=${THESIS_WORK:-$HOME/thesis-data}/corpus_ext_2020_2026
ST="Baden-Württemberg Bayern Berlin Brandenburg Bremen Hamburg Hessen Mecklenburg-Vorpommern Niedersachsen Nordrhein-Westfalen Rheinland-Pfalz Saarland Sachsen Sachsen-Anhalt Schleswig-Holstein Thüringen"
rm -rf $C; mkdir -p $C
python3 -u validation_corpus_audit.py --cache $C --from 2020-04-01 --to 2026-12-31 --states $ST --workers 3
python3 -u validation_corpus_audit.py --cache $C --rebuild --states $ST --workers 3
python3 -u clean_corpus.py --cache $C --out ${V}_v8_mps --workers 3
export CABINET_CORPUS=${V}_v8_mps/speeches.csv.gz CABINET_TIMELINE=state_timeline_2020_2026.json
python3 -u build_cabinet_roster.py candidates
python3 -u build_cabinet_roster.py match
python3 -u apply_cabinet_roster.py ${V}_v8_mps ${V}_v8
echo RUN V8 DONE

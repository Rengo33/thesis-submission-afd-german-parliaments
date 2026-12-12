#!/bin/bash
# Corpus to March 2020, step 2, run in ../src after 1_reparse.sh has parsed every state again:
# the cache of the first build is copied to cache_backup_v5_2 and removed, validation_corpus_audit.py builds the cache and
# then the rebuild, and clean_corpus.py writes corpus_clean_v5_3_mps with the Jev join decisions of the SpeakGer fallback
# sittings (government members not yet assigned). Next step: 3_finish.py.
set -e
cd "$(dirname "$0")/../src"
C=~/thesis-data/corpus_2009_2020q1_2026-11-12
OUT=~/thesis-data/corpus_clean_v5_3_mps
mkdir -p ~/thesis-data/cache_backup_v5_2
for f in $C/*.pkl $C/*_cache.json; do [ -e ~/thesis-data/cache_backup_v5_2/$(basename "$f") ] || cp "$f" ~/thesis-data/cache_backup_v5_2/; done
rm -f $C/*.pkl $C/*_cache.json
# --states is required: without it the audit takes only the DiD analysis states and silently skips Bayern and Hessen
ST="Baden-Württemberg Bayern Berlin Brandenburg Bremen Hamburg Hessen Mecklenburg-Vorpommern Niedersachsen Nordrhein-Westfalen Rheinland-Pfalz Saarland Sachsen Sachsen-Anhalt Schleswig-Holstein Thüringen"
python3 -u validation_corpus_audit.py --cache $C --from 2009-01-01 --to 2020-03-31 --states $ST --workers 4
python3 -u validation_corpus_audit.py --cache $C --rebuild --states $ST --workers 4
rm -rf $OUT
python3 -u clean_corpus.py --cache $C --out $OUT --joins-jev ~/thesis-data/corpus_clean_2026-11-12/joins_jev_all.csv.gz --workers 4
echo PART 1 DONE

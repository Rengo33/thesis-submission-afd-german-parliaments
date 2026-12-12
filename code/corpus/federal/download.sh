# Raw inputs of the federal corpus into BT_DIR/raw: Open Discourse (Harvard Dataverse: speeches, factions, politicians,
# electoral terms), the member records (MdB-Stammdaten) and the official XML records of the 21st term from sitting 50
# until three sitting numbers in a row are missing.
set -u
mkdir -p "${BT_DIR:?set BT_DIR}/raw/opendiscourse" "$BT_DIR/raw/stammdaten" "$BT_DIR/raw/xml/21"
cd "$BT_DIR/raw/opendiscourse"
for p in "4745985 speeches.csv" "6544758 factions.tab" "6544762 politicians.tab" "6544754 electoral_terms.tab"; do set -- $p; curl -sL -o $2 "https://dataverse.harvard.edu/api/access/datafile/$1?format=original"; echo "$2 $(stat -c %s $2)"; done
cd ../stammdaten && curl -s -o mdb.zip https://www.bundestag.de/resource/blob/472878/MdB-Stammdaten.zip && unzip -o -q mdb.zip && ls -la
cd ../xml/21; miss=0
for n in $(seq 50 300); do f=21$(printf %03d $n).xml; c=$(curl -s -o $f -w "%{http_code}" https://dserver.bundestag.de/btp/21/$f); if [ "$c" != 200 ]; then rm -f $f; miss=$((miss+1)); [ $miss -ge 3 ] && break; else miss=0; fi; sleep 0.3; done
ls | wc -l; ls | tail -2; echo ALLDONE

"""Rebuild plenary speeches from official Landtag protocols, in SpeakGer's format.

  python3 rebuild_protocols.py Rheinland-Pfalz --term 17 --sessions 1-37 [--validate 38-40]
  python3 rebuild_protocols.py Bremen --term 17 --sessions 40-86 --validate 30-39
  python3 rebuild_protocols.py Niedersachsen --term 16 --sessions 97-153 --validate 90-96
  python3 rebuild_protocols.py Bayern --term 18 --sessions 1-152      # official term numbers
  python3 rebuild_protocols.py Bayern --term 17 --sessions 134-134     # gaps in SpeakGer

Fills sessions that SpeakGer lost or corrupted.
Output goes to data/rebuilt/<state>.csv, which speakger.read_state() substitutes for
SpeakGer's rows of the same (term, session). Re-running for a state merges by (term, session).

Format choices mirror SpeakGer so the rest of the pipeline reads both alike: one row per stretch of
speech between interjections (SpeakGer splits there too, which matters for the minimum-length
filter), parenthesised interjections as their own rows with Interjection=True, presiding officers
Chair=True, government members labelled with their party if they are MPs of that term (as
SpeakGer does) and "['other']" otherwise. MP party is read from the protocol line, i.e. the party
on that day. Dates come from spec/session_dates_official.csv. --validate rebuilds sessions
SpeakGer has right and compares per-party counts and words.
"""
from __future__ import annotations
import argparse, html, json, re, subprocess, time, urllib.error, urllib.request
from pathlib import Path
import pandas as pd
from config import PIPELINE, SPEC, SPEAKGER

# Academic titles before a name, including "Dr. h.c." (Hessen: Vizepräsident Dr. h.c. Jörg-Uwe Hahn) and "MUDr. PhDr. / Univ. Prag"
# (Niedersachsen); without them the header line is missed and the text goes to the chair or the speaker before.
TITLES = r"(?:(?:(?:Dr|Prof|MUDr|PhDr|Dipl\.-[A-Z][a-z]+|Dr\.-[A-Z][a-z]+|habil)\.|h\.\s?c\.|Professorin|Professor|Frau|/|\(?Univ\.\s+[A-ZÄÖÜ][a-zäöüß]+\)?)\s+)*"   # "Prof. (Univ. Lima) Dr. Peter Bauer" (Bayern)
# Lowercase particles inside names: "Willi van Ooyen", "Dr. Ulrich von Lochow", "Mark Tom von der Heide"
# A name may start with a particle ("Dr. vom Bruch", Bremen) or an initial ("Prof. Dr. R. Alexander Lorz", Hessen).
# At the start only one particle that begins a surname; "von der SPD: ..." and "den Punkt (CDU): ..." are text, not headers.
# Upper-case initials incl. Turkish/Slavic letters ("Sülmez Çolak", "İlayda Bostancıeri")
UP = "A-ZÄÖÜÇİŞĞÉÈÁÀÓŠČŽŁ"
# "und" only inside "von und zu" ("Philipp Graf von und zu Lerchenfeld"): a free "und" would let ministry names into the speaker
# name ("Minister für Verkehr und Infrastruktur Winfried Hermann" would become "Verkehr und Infrastruktur Winfried Hermann").
PART = r"(?:(?:von und zu|von|van|vom|zu|zum|zur|der|den|de|di|da|ter|ten)\s+)*"
NAME = TITLES + rf"(?:(?:von|van|vom|zu|de|ter|ten)\s+)?[{UP}](?:[\w\-]+|\.)(?:\s+" + PART + rf"[{UP}][\w\-.]+){{0,4}}"
# Ordinals ("Zweite Vizepräsidentin", Sachsen and Bayern) and "Alterspräsident(in)" (constituent sittings) mark chair lines too;
# without them the chair's text goes to the speech before (checks/audit_rows.py counts such cases).
ORD = r"(?:(?:Erste|Zweite|Dritte|Vierte|Fünfte|Sechste)[r]?\s+|\d\.\s+)?"
CHAIR = ORD + r"(?:Vize|Alters)?[Pp]räsident(?:in)?"
# "*)" = not checked by the speaker (Bremen writes "*) :"); Hamburg adds "(unterbrechend)"/"(fortfahrend)"
STAR = r"(?:\s*\((?:unterbrechend|fortfahrend)\))?(?:\s*\*\s?\)?)?\s*"   # "*)", "* )" and "*" (Bremen 19)
LINKE, GRUENE = "['linke/pds/sed']", "['die grünen']"

STATES = {
    "Rheinland-Pfalz": dict(
        url="https://dokumente.landtag.rlp.de/landtag/plenarprotokolle/{s}-P-{t}.pdf", top=40,
        party={"CDU": "['cdu']", "SPD": "['spd']", "AfD": "['afd']", "FDP": "['fdp']",
               "BÜNDNIS 90/DIE GRÜNEN": GRUENE, "fraktionslos": "['fraktionslos']",
               "FREIE WÄHLER": "['fw']", "Gruppe FREIE WÄHLER": "['fw']"},      # term 18 (2021): same party label as in Bayern
        mp=r"Abg\.\s+(?P<mp>.+?),\s+(?P<party>CDU|SPD|AfD|FDP|BÜNDNIS 90/DIE GRÜNEN|Gruppe FREIE WÄHLER|FREIE WÄHLER|fraktionslos)",
        gov=r"(?:Staats)?[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=False, inline=False,
        # Terms 15 and 16 use another file name; long sittings come in parts (-I, -II), merged by hand.
        terms={15: dict(url="https://dokumente.landtag.rlp.de/landtag/plenarprotokolle/PLPR-Sitzung-{t}-{s:03d}.pdf"),
               16: dict(url="https://dokumente.landtag.rlp.de/landtag/plenarprotokolle/PLPR-Sitzung-{t}-{s:03d}.pdf")}),
    "Niedersachsen": dict(
        url="https://www.landtag-niedersachsen.de/parlamentsdokumente/steno/{t}_wp/endber{s:03d}.pdf",
        top=40,
        party={"CDU": "['cdu']", "SPD": "['spd']", "FDP": "['fdp']", "GRÜNE": GRUENE, "LINKE": LINKE,
               "AfD": "['afd']", "fraktionslos": "['fraktionslos']"},     # AfD from term 18 (Nov 2017)
        mp=rf"(?P<mp>{NAME})\s+\((?P<party>CDU|SPD|FDP|GRÜNE|LINKE|AfD|fraktionslos)\)",
        gov=r"\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=False, inline=False),
    "Bremen": dict(
        url="https://www.bremische-buergerschaft.de/dokumente/wp{t}/land/protokoll/P{t}L{s:04d}.pdf",
        top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "FDP": "['fdp']", "DIE LINKE": LINKE,
               "Bündnis 90/Die Grünen": GRUENE, "BIW": "['other']", "DVU": "['other']", "AfD": "['afd']",
               "ALFA": "['other']", "LKR": "['other']", "M.R.F.": "['other']", "Die Linke": LINKE, "BÜNDNIS 90/DIE GRÜNEN": GRUENE,
               "Bündnis Deutschland": "['other']", "BÜNDNIS DEUTSCHLAND": "['other']", "BA-Gruppe": "['other']",   # term 21 (2023)
               "parteilos": "['fraktionslos']", "fraktionslos": "['fraktionslos']"},
        # "Abg. X (SPD):" until about 2018, then "Abgeordneter X (SPD):"
        mp=rf"(?:Abg\.|Abgeordnete[r]?)\s+(?P<mp>{NAME})\s+\((?P<party>CDU|SPD|FDP|DIE LINKE|Die Linke|Bündnis 90/Die Grünen|BÜNDNIS 90/DIE GRÜNEN|Bündnis Deutschland|BÜNDNIS DEUTSCHLAND|BA-Gruppe|AfD|ALFA|LKR|M\.R\.F\.|BIW|DVU|parteilos|fraktionslos)\)",
        gov=r"Bürgermeister(?:in)?|Senator(?:in)?|Staatsrat|Staatsrätin",
        gov_first=True, inline=True),
    # Berlin, Hessen, NRW, Sachsen-Anhalt. Government members without a roster match stay 'other' here;
    # apply_cabinet_roster.py assigns their party from the cabinet lists.
    "Berlin": dict(
        url="https://www.parlament-berlin.de/ados/{t}/IIIPlen/protokoll/plen{t}-{s:03d}-pp.pdf", top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "GRÜNE": GRUENE, "Grüne": GRUENE, "LINKE": LINKE,
               "Linksfraktion": LINKE, "FDP": "['fdp']", "AfD": "['afd']", "PIRATEN": "['piraten']",
               "fraktionslos": "['fraktionslos']"},
        # term 16 (2006-2011) writes "(Grüne)" and "(Linksfraktion)"
        mp=rf"(?P<mp>{NAME})\s+\((?P<party>CDU|SPD|GRÜNE|Grüne|LINKE|Linksfraktion|FDP|AfD|PIRATEN|fraktionslos)\)",
        gov=r"Regierende[r]?\s+Bürgermeister(?:in)?|Bürgermeister(?:in)?|Senator(?:in)?|Staatssekretär(?:in)?",   # state secretaries answer in question time
        gov_first=True, inline=True, brackets="[]"),
    "Hessen": dict(
        url="https://starweb.hessen.de/cache/PLPR/{t}/{r}/{s:05d}.pdf", top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "BÜNDNIS 90/DIE GRÜNEN": GRUENE, "DIE LINKE": LINKE,
               "FDP": "['fdp']", "Freie Demokraten": "['fdp']", "AfD": "['afd']", "fraktionslos": "['fraktionslos']"},
        mp=rf"(?P<mp>{NAME})(?:\s+\([^)]*\))?\s+\((?P<party>CDU|SPD|BÜNDNIS 90/DIE GRÜNEN|DIE LINKE|FDP|Freie Demokraten|AfD|fraktionslos)\)",
        gov=r"\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=False, inline=True),
    "Nordrhein-Westfalen": dict(
        url="https://www.landtag.nrw.de/portal/WWW/dokumentenarchiv/Dokument/MMP{t}-{s}.pdf", top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "GRÜNE": GRUENE, "FDP": "['fdp']", "PIRATEN": "['piraten']",
               "AfD": "['afd']", "LINKE": LINKE, "DIE LINKE": LINKE, "fraktionslos": "['fraktionslos']"},
        # "Thomas Kutschaty *) (SPD):" = not checked by the speaker; frequent from 2020 (about 30% of the headers)
        mp=rf"(?P<mp>{NAME})(?:\s*\*\))?\s+\((?P<party>CDU|SPD|GRÜNE|FDP|PIRATEN|AfD|DIE LINKE|LINKE|fraktionslos)\)",
        gov=r"\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=False, inline=True),
    "Sachsen-Anhalt": dict(
        url="https://padoka.landtag.sachsen-anhalt.de/files/plenum/wp{t}/{s:03d}stzg.pdf", top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "DIE LINKE": LINKE, "Die Linke": LINKE, "GRÜNE": GRUENE, "AfD": "['afd']",
               "FDP": "['fdp']", "BSW": "['bsw']", "fraktionslos": "['fraktionslos']"},      # BSW: term 9 (2026)
        mp=rf"(?P<mp>{NAME})(?:\s+\([^)]*\))?\s+\((?P<party>CDU|SPD|DIE LINKE|Die Linke|GRÜNE|AfD|FDP|BSW|fraktionslos)\)",   # "Büttner (Staßfurt) (AfD)"
        gov=r"\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_paren=True, gov_first=False, inline=True,
        # Term 6 (2011-2016) wrote "Herr Barthel (CDU):", "Präsident Herr Gürth:" and
        # "Herr Dorgerloh, Kultusminister:".
        # Term 5 (2006-2011) wrote ministers as "Herr Bullerjahn, Minister der Finanzen:".
        terms={5: dict(gov_paren=False),
               6: dict(
            mp=rf"(?:Herr|Frau)\s+(?P<mp>{NAME})(?:\s+\([^)]*\))?\s+\((?P<party>CDU|SPD|DIE LINKE|GRÜNE|AfD|FDP|fraktionslos)\)",   # "Herr Krause (Salzwedel) (DIE LINKE)"
            chair=ORD + r"(?:Vize|Alters)?[Pp]räsident(?:in)?(?:\s+(?:Herr|Frau))?",
            gov_paren=False)}),
    "Baden-Württemberg": dict(
        url="https://www.landtag-bw.de/files/live/sites/LTBW/files/dokumente/WP{t}/Plp/{t}_{s:04d}_{d:%d%m%Y}.pdf",
        top=60,
        party={"CDU": "['cdu']", "GRÜNE": GRUENE, "SPD": "['spd']", "FDP/DVP": "['fdp']", "AfD": "['afd']",
               "fraktionslos": "['fraktionslos']", "(fraktionslos)": "['fraktionslos']"},   # "Abg. Dr. Wolfgang Gedeon (fraktionslos):"
        mp=rf"Abg\.\s+(?P<mp>{NAME})\s+(?P<party>CDU|GRÜNE|SPD|FDP/DVP|AfD|fraktionslos|\(fraktionslos\))",
        # "Ministerin für Kultus, Jugend und Sport Dr. Susanne Eisenmann:"
        gov=r"\w*[Mm]inister(?:in)?(?:\s+(?:für|des|der|im|und)\b[^:]*?)?|Ministerpräsident(?:in)?"
            r"|Staatssekretär(?:in)?(?:\s+(?:im|für|des|der)\b[^:]*?)?",
        chair=r"(?:Stellv\.\s+)?" + ORD + r"(?:Vize|Alters)?[Pp]räsident(?:in)?",
        gov_first=True, inline=True),
    "Schleswig-Holstein": dict(
        url=("https://www.landtag.ltsh.de/export/sites/ltsh/infothek/wahl{t}/plenum/plenprot/{d:%Y}/"
             "{t}-{s:03d}_{d:%m-%y}.pdf"), top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "BÜNDNIS 90/DIE GRÜNEN": GRUENE, "FDP": "['fdp']",
               "AfD": "['afd']", "SSW": "['ssw']", "PIRATEN": "['piraten']", "DIE LINKE": LINKE,
               "fraktionslos": "['fraktionslos']"},
        mp=rf"(?P<mp>{NAME})\s+\[(?P<party>CDU|SPD|BÜNDNIS 90/DIE GRÜNEN|FDP|AfD|SSW|PIRATEN|DIE LINKE|fraktionslos)\]",
        gov=r"\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=False, inline=True),
    "Brandenburg": dict(
        url="https://www.parlamentsdokumentation.brandenburg.de/starweb/LBB/ELVIS/parladoku/w{t}/plpr/{s}.pdf",
        top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "DIE LINKE": LINKE, "FDP": "['fdp']", "GRÜNE/B90": GRUENE,
               "B90/GRÜNE": GRUENE, "AfD": "['afd']", "BSW": "['bsw']", "BVB/FREIE WÄHLER": "['fw']",
               "BVB/FREIE WÄHLER Gruppe": "['fw']", "BVB/FW": "['fw']", "BVB/FW Gruppe": "['fw']", "Die Linke": LINKE,
               "WfB-Gruppe": "['other']", "fraktionslos": "['fraktionslos']",
               "DVU": "['other']", "BÜNDNIS 90/DIE GRÜNEN": GRUENE},   # DVU: term 4 (to 2009)
        mp=rf"(?P<mp>{NAME})\s+\((?P<party>CDU|SPD|DIE LINKE|Die Linke|FDP|GRÜNE/B90|B90/GRÜNE|AfD|BSW|BVB/FREIE WÄHLER Gruppe|BVB/FREIE WÄHLER|BVB/FW Gruppe|BVB/FW|WfB-Gruppe|DVU|BÜNDNIS 90/DIE GRÜNEN|fraktionslos)\)",   # term 7: "BVB/FW"; term 8: BSW
        # BVB/FW lost group status in term 6; its three MPs then appear as "(fraktionslos)".
        fraktionslos_named={6: {"vida": "['fw']", "schulze": "['fw']", "schülzke": "['fw']"}},
        # "Minister Schröter:" or "Minister für Bildung, Jugend und Sport Baaske:"
        gov=r"\w*[Mm]inister(?:in)?(?:\s+(?:für|des|der|im|und)\b[^:]*?)?|Ministerpräsident(?:in)?"
            r"|Staatssekretär(?:in)?(?:\s+(?:im|für|des|der)\b[^:]*?)?",
        gov_first=True, inline=True,
        # Term 8 (from Oct 2024) writes "Dr. Dietmar Woidke (Ministerpräsident):" and
        # "Robert Crumbach (Minister der Finanzen und für Europa):".
        terms={8: dict(gov_paren=True)}),
    # Hamburg and Saarland answer only German IPs: PDFs are downloaded from a German address into
    # data/raw_protocols (Hamburg via spec/parldok_Hamburg.csv, Saarland via the file name).
    "Hamburg": dict(
        index="parldok_Hamburg.csv", top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "GAL": GRUENE, "GRÜNE": GRUENE, "DIE LINKE": LINKE, "Die Linke": LINKE,
               "FDP": "['fdp']", "AfD": "['afd']", "fraktionslos": "['fraktionslos']"},
        mp=rf"(?P<mp>{NAME})\s+(?P<party>CDU|SPD|GAL|GRÜNE|DIE LINKE|Die Linke|FDP|AfD|fraktionslos)",
        gov=r"(?:Erste[r]?\s+|Zweite[r]?\s+)?Bürgermeister(?:in)?|Senator(?:in)?|Staatsrat|Staatsrätin",
        chair=ORD + r"(?:Vize|Alters)?[Pp]räsident(?:in)?",
        gov_first=True, inline=True),
    "Saarland": dict(
        url="https://www.landtag-saar.de/Downloadfile.ashx?FileName=PlPr{t}_{s:03d}.pdf", top=60,
        party={"CDU": "['cdu']", "SPD": "['spd']", "DIE LINKE": LINKE, "LINKE": LINKE, "FDP": "['fdp']", "B 90/GRÜNE": GRUENE,
               "B90/GRÜNE": GRUENE, "GRÜNE": GRUENE, "PIRATEN": "['piraten']", "AfD": "['afd']",
               "SAAR-LINKE": LINKE,                  # two Linke MPs expelled from the Linke group, Nov 2021 to March 2022 (term 16); coded Linke
               "fraktionslos": "['fraktionslos']"},
        mp=rf"Abg\.\s+(?P<mp>{NAME})\s+\((?P<party>CDU|SPD|DIE LINKE|SAAR-LINKE|LINKE|FDP|B 90/GRÜNE|B90/GRÜNE|GRÜNE|PIRATEN|AfD|fraktionslos)\)",
        gov=r"Minister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=True, inline=True),
    # ParlDok databases: the PDF address comes from spec/parldok_<state>.csv (parldok_index.py).
    "Mecklenburg-Vorpommern": dict(
        index="parldok_Mecklenburg-Vorpommern.csv", top=60, delay=4,
        party={"SPD": "['spd']", "CDU": "['cdu']", "DIE LINKE": LINKE, "Die Linke": LINKE, "AfD": "['afd']",
               "BÜNDNIS 90/DIE GRÜNEN": GRUENE, "NPD": "['other']", "FDP": "['fdp']", "BMV": "['other']", "Freie Wähler/BMV": "['other']",
               "fraktionslos": "['fraktionslos']"},
        mp=rf"(?P<mp>{NAME}),\s+(?P<party>SPD|CDU|DIE LINKE|Die Linke|AfD|BÜNDNIS 90/DIE GRÜNEN|NPD|FDP|Freie Wähler/BMV|BMV|fraktionslos)(?:\s*\((?:zur|zu|in)\s[^)]{{2,40}}\))?",   # "Heinz Müller, SPD (zur Geschäftsordnung):"
        gov=r"Minister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=True, inline=True),
    "Thüringen": dict(
        index="parldok_Thüringen.csv", top=60,
        party={"CDU": "['cdu']", "DIE LINKE": LINKE, "Die Linke": LINKE, "SPD": "['spd']", "BÜNDNIS 90/DIE GRÜNEN": GRUENE,
               "Gruppe der FDP": "['fdp']", "Gruppe der BfTh": "['other']",      # term 7: FDP lost group status, Bürger für Thüringen
               "Thüringen.Gerecht": "['bsw']",       # the former BSW group from Sept 2026 (term 8); coded BSW
               "AfD": "['afd']", "FDP": "['fdp']", "NPD": "['other']", "BSW": "['bsw']", "fraktionslos": "['fraktionslos']"},   # BSW: term 8 (2024)
        mp=rf"Abgeordnete[r]?\s+(?P<mp>{NAME}),\s+(?P<party>CDU|DIE LINKE|Die Linke|SPD|BÜNDNIS 90/DIE GRÜNEN|AfD|FDP|Gruppe der FDP|Gruppe der BfTh|Thüringen\.Gerecht|NPD|BSW|fraktionslos)",
        gov=r"\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        gov_first=False, inline=True),
    # EDAS serves a file only after its viewer page was requested once (`warm`). Term 5 and 6
    # protocols checked. NPD is "other" in SpeakGer.
    "Sachsen": dict(
        url="https://ws.landtag.sachsen.de/images/{t}_PlPr_{s}_201_1_1_.pdf",
        warm="https://edas.landtag.sachsen.de/viewer/viewer_navigation.aspx?dok_nr={s}&dok_art=PlPr&leg_per={t}&pos_dok=1&dok_id=undefined",
        top=55,
        party={"CDU": "['cdu']", "SPD": "['spd']", "FDP": "['fdp']", "DIE LINKE": LINKE, "Die Linke": LINKE, "Linksfraktion": LINKE,
               "GRÜNE": GRUENE, "BÜNDNISGRÜNE": GRUENE, "NPD": "['other']", "AfD": "['afd']", "BSW": "['bsw']", "fraktionslos": "['fraktionslos']"},   # BSW: term 8 (2024)
        # Terms 4-5 wrote "Caren Lay, Linksfraktion:"
        mp=rf"(?P<mp>{NAME}),\s+(?P<party>CDU|SPD|FDP|DIE LINKE|Die Linke|Linksfraktion|BÜNDNISGRÜNE|GRÜNE|NPD|AfD|BSW|fraktionslos)",
        gov=r"Staatsminister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        chair=ORD + r"(?:Vize|Alters)?[Pp]räsident(?:in)?",   # Sachsen writes "Erste Vizepräsidentin" from 2019
        gov_first=False, inline=True,
        # Government members not found in the roster: CDU-led cabinets; coalition partners named.
        gov_default={4: "['cdu']", 5: "['cdu']", 6: "['cdu']", 7: "['cdu']"},
        gov_named={4: {"thomas jurk": "['spd']", "eva-maria stange": "['spd']"},
                   5: {"sven morlok": "['fdp']", "jürgen martens": "['fdp']"},
                   6: {"martin dulig": "['spd']", "eva-maria stange": "['spd']", "petra köpping": "['spd']"},
                   7: {"martin dulig": "['spd']", "petra köpping": "['spd']", "wolfram günther": GRUENE,
                       "katja meier": GRUENE}}),
    # Files carry the date in their name; SpeakGer numbers Bayern terms one higher than official.
    "Bayern": dict(
        url=("https://www.bayern.landtag.de/www/ElanTextAblage_WP{t}/Protokolle/{t}%20Wahlperiode%20Kopie/"
             "{t}%20WP%20Plenum%20Kopie/{s:03d}%20PL%20{d:%d%m%y}%20ges%20endg%20Kopie.pdf"),
        top=70,   # terms 16 and 17 print the page header at y = 62 ("Plenarprotokoll 16/11 v. 4.02.2009"); text starts at 95 or lower
        party={"CSU": "['csu']", "FREIE WÄHLER": "['fw']", "FW": "['fw']", "GRÜNE": GRUENE, "AfD": "['afd']",
               "SPD": "['spd']", "FDP": "['fdp']", "fraktionslos": "['fraktionslos']"},
        mp=rf"(?P<mp>{NAME})\s+\((?P<party>CSU|FREIE WÄHLER|FW|GRÜNE|AfD|SPD|FDP|fraktionslos)\)",
        gov=r"Staatsminister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?",
        chair=ORD + r"(?:Vize|Alters)?[Pp]räsident(?:in)?",   # also the female forms ("Vierte Vizepräsidentin")
        gov_first=True, inline=True, period_offset=1,
        # SpeakGer's roster has no Bayern MPs after its term 14, so ministers' parties come from the
        # cabinet lists (Kabinett Söder I/II, Wikipedia revids in the file).
        gov_party=SPEC / "bayern_cabinet_party_2018_2023.json",
        # Kabinett Seehofer II and Söder I (2013-2018) were CSU-only, so in official term 17 any
        # government member not found in the roster is CSU.
        gov_default={17: "['csu']", 16: "['csu']"},
        # Kabinett Seehofer I (2008-2013) was CSU-FDP; its FDP members:
        gov_named={16: {"martin zeil": "['fdp']", "wolfgang heubisch": "['fdp']", "katja hessel": "['fdp']",
                        "thomas hacker": "['fdp']"}}),
}
W, H, BOTTOM = 595, 842, 30
MARGIN = re.compile(r"^\(?[A-D]\)\s*$|^\*\)")           # Bremen margin letters, footnote marks
# "Schluss der Sitzung: 21.13 Uhr" ends the protocol; "am Ende der Sitzung" in a speech does not.
# Hessen ends with "(Schluss: 19:36 Uhr)" and prints the written answers of question time after it (annex, not spoken).
END = re.compile(r"^\(?(?:Ende|Schluss) der Sitzung\s*(?::|\d{1,2}[.:]\d{2})|^\(Schluss:\s*\d{1,2}[.:]\d{2}\s*Uhr\)")


ZQ = re.compile(r"Zwischenfrage|Zwischenbemerkung|Zwischenintervention|Zusatzfrage|Nachfrage|[Gg]estatten|erlauben Sie"
                r"|(?:Frage|Bemerkung)\s+(?:des|der)\s+(?:Herrn\s+|Frau\s+)?(?:Abgeordneten|Kolleg)")
# "Jörg Hamann (fortfahrend):" resumes a speaker after an interposed question (Hamburg); no party given.
# The current speaker's name alone in brackets at the top of a page ("(Dr. Robbin Juhnke)", Berlin; "(Vanessa Mohnke)", Hamburg):
# page furniture, not speech or interjection.
RUNNING = re.compile(rf"^\((?P<name>{NAME})\)$")
CONT = re.compile(rf"^(?P<name>{NAME})\s*\((?:fortfahrend|weiter)\)\s*:\s*(?P<rest>.*)$")
NOT_A_NAME = re.compile(r"\b(?:Fraktion|Antrag|Drucksache|Bericht|Beschluss)\b")
DASH = re.compile(r"^\s*[-–]\s+(?=[A-ZÄÖÜ])")


# An attendance list ("Abg. Dr. Bernhard Alscher, fraktionslos, Abg. Horst Gies, CDU, ...") at the start of a row: two entries or more.
ATTENDANCE = re.compile(r"\s*(?:(?:Vize)?[Pp]räsident(?:in)?\s+[^,;:]{3,60}[,;]\s+|Abg\.\s+[^,;:]{3,60},\s+[^,;:]{2,45}[,;]\s+){2,}")
# A committee rapporteur ("Abg. Wagner (CDU), Berichterstatter:", "Carsten Borchert (Berichterstatter):", "Stefan Wenzel (GRÜNE),
# Berichterstatter:"): the report is not party speech and goes to a chair-like row in every state.
RAPPORTEUR = re.compile(rf"^(?:Abg\.\s+|Abgeordnete[r]?\s+)?(?P<name>{NAME})(?:\s*\([^)]{{1,40}}\))?\s*,?\s*\(?Berichterstatter(?:in)?\)?"
                        rf"(?:\s+(?:zu|für|zum|zur|des|der)\s[^:]{{0,80}})?\s*:\s*(?P<rest>.*)$")
# A table-of-contents line: "…" followed by a page number or several "…" in a row.
TOC_ELLIPSIS = re.compile(r"…\s*\d|…{2,}|(?:…\s*){3,}")
# A surname with a particle at the line start, directly followed by its comma, bracket or colon ("von Ammon, Staatssekretär:").
PARTICLE_NAME = re.compile(rf"(?:von|van|vom|zu|de|ter|ten)\s+[{UP}][\w\-]+\s*[,(\[:]")


def speaker_re(c: dict) -> re.Pattern:
    # "Prof. Dr. Hoff, geschäftsführender Minister für ...:" (Thüringen): an acting government after an election
    g = rf"(?:(?:[Gg]eschäftsführende|[Kk]ommissarische|[Aa]mtierende)[r]?\s+)?(?:{c['gov']})"
    gov = (rf"(?P<gname>{NAME})\s+\((?P<gov>{g})\b[^)]*\)" if c.get("gov_paren")
           else rf"(?P<gov>{g})\s+(?P<gname>{NAME})(?:\s*\([^)]*\))?" if c["gov_first"]
           else rf"(?P<gname>{NAME})(?:\s*\*\)\s*)?,\s+(?P<gov>{g})\b[^:()]*")
    tail = r":\s*(?P<rest>.*)$" if c["inline"] else r":\s*$"
    # "Antwort Name, Minister:" = written answer (Hessen); "Vizepräsidentin X (Bündnis 90/Die Grünen):" = chair with a party (Bremen)
    # "Frage 140 – Lisa Gnadl (SPD): Ich frage ..." = written question (Hessen)
    return re.compile(rf"^(?:Zwischen(?:frage|bemerkung) von\s+|Antwort\s+|Frage\s+\d+\s+[–-]\s+)?(?:{c['mp']}|(?P<chair>{c.get('chair', CHAIR)})\s+(?P<cname>{NAME})"
                      rf"(?:\s*\((?!unterbrechend|fortfahrend)[^)]{{2,40}}\))?|{gov}){STAR}{tail}")


def pdf(state: str, term: int, s: int, date: str | None = None) -> Path:
    p = PIPELINE / "data" / "raw_protocols" / state / str(term) / f"{s}.pdf"
    if p.exists() and p.read_bytes()[:4] != b"%PDF":     # a saved error page, not a protocol
        p.unlink()
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        d = pd.Timestamp(date) if date else None       # only Bayern needs the date in the URL
        c = config(state, term)
        if "index" in c:                                 # ParlDok: look the document id up
            ix = pd.read_csv(SPEC / c["index"], dtype={"number": str})
            hit = ix[(ix.term == term) & (ix.number.str.strip() == str(s))]
            if hit.empty:
                raise ValueError(f"not in {c['index']}: {term}/{s}")
            url = hit.url.iloc[0]
        else:
            url = c["url"].format(s=s, t=term, d=d, r=s % 10)
        time.sleep(STATES[state].get("delay", 0))      # MV's ParlDok answers bursts with 503
        if "warm" in STATES[state]:                   # the viewer page also names the file
            page = urllib.request.urlopen(STATES[state]["warm"].format(s=s, t=term), timeout=60).read().decode("latin-1")
            link = re.search(r"https://ws\.landtag\.sachsen\.de/images/[^'&\"]+\.pdf", page)
            url = link.group(0) if link else url
        for attempt in range(4):                     # Bayern answers bursts with 503
            try:
                body = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "thesis-research"}),
                                              timeout=120).read()
                if body[:4] != b"%PDF":                  # e.g. a redirect to the Landtag homepage
                    raise ValueError(f"not a PDF: {url}")
                p.write_bytes(body)
                break
            except urllib.error.HTTPError as e:
                if e.code != 503 or attempt == 3:
                    raise
                time.sleep(15 * (attempt + 1))
    return p


LINE = re.compile(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)"[^>]*>(.*?)</line>', re.S)
WORD = re.compile(r"<word[^>]*>(.*?)</word>")
PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)


def text(p: Path, top: int) -> list[str]:
    """Two-column pages, read from word coordinates: each whole line goes to the column its
    left edge lies in, left column first (cropping at the page middle would cut long lines).
    A line that crosses the page middle (a full-width heading such as "Erklärung zu Protokoll" or an
    agenda item in Sachsen) ends a block: the lines below it are a new two-column block, read after
    the one above, so that Sachsen and Thüringen pages do not mix two speeches.
    Single-column pages are read line by line from top to bottom."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", p, "-"], capture_output=True, text=True).stdout
    lines = []
    for w, h, body in PAGE.findall(xml):
        mid, h = float(w) / 2, float(h)
        items = []
        for x0, y0, x1, inner in LINE.findall(body):
            y0 = float(y0)
            if y0 < top or y0 > h - BOTTOM:
                continue
            t = html.unescape(" ".join(WORD.findall(inner))).strip()
            if t and not t.isdigit() and not MARGIN.match(t):
                items.append((y0, float(x0), float(x1), t))
        page, block = [], 0
        for y0, x0, x1, t in sorted(items):
            if x0 < mid - 5 and x1 > mid + 5:            # full width: a block of its own
                block += 1
                page.append((block, False, y0, t))
                block += 1
            else:
                page.append((block, x0 >= mid - 5, y0, t))
        lines += [t for *_, t in sorted(page)]
    return lines


# Soft hyphen (U+00AD): newer protocols (Saarland term 17, Rheinland-Pfalz 18/19, Berlin 20, Baden-Württemberg) end a
# broken word with it instead of "-". It only ever marks a break inside a word, so it goes together with the gap after it.
SOFT = re.compile("\u00ad\\s*")


def dehyphen(lines: list[str]) -> str:
    """Join body lines; 'Unfä-' + 'higkeit' -> 'Unfähigkeit', but keep 'Ein-' + 'und Ausfuhr'."""
    out = ""
    for l in lines:
        if out.endswith("-") and l[:1].islower() and l.split(" ", 1)[0] not in ("und", "oder", "bis", "sowie"):
            out = out[:-1] + l
        else:
            out = f"{out} {l}" if out else l
    return " ".join(SOFT.sub("", out).split())


def glue(parts: list[str]) -> str:
    """Join wrapped header lines; "(BÜNDNIS 90/DIE GRÜ-" + "NEN):" becomes "...GRÜNEN):"."""
    out = parts[0]
    for p in parts[1:]:
        out = (out[:-1] + p if out.endswith("\u00ad") or (out.endswith("-") and not out.endswith(" -") and p[:1].isalpha())
               else f"{out} {p}")
    return out


def join_wrapped(lines: list[str], spk: re.Pattern, o: str = "(") -> list[str]:
    """A speaker line may wrap over up to three lines ('Abg. X, BÜNDNIS 90/DIE' + 'GRÜNEN:').
    Join only if the joined text is a speaker line and the continuation alone is not."""
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if not spk.match(l) and not l.startswith(o) and len(l) < 110:   # Bayern minister lines wrap at ~90 chars
            for k in (1, 2):
                if spk.match(glue(lines[i:i + k + 1])) and not spk.match(glue(lines[i + 1:i + k + 1])):
                    out.append(glue(lines[i:i + k + 1])); i += k + 1
                    break
            else:
                out.append(l); i += 1
        else:
            out.append(l); i += 1
    return out


def config(state: str, term: int | None = None) -> dict:
    """State config with per-term overrides (protocol layouts change between terms)."""
    return {**STATES[state], **STATES[state].get("terms", {}).get(term, {})}


def parse(lines: list[str], state: str, term: int | None = None) -> list[dict]:
    c = config(state, term)
    o, cl = c.get("brackets", "()")                   # Berlin marks interjections with [ ]
    spk = speaker_re(c)
    lines = join_wrapped(lines, spk, o)
    rows, cur, body, paren, depth, started = [], None, [], [], 0, False
    # Interposed questions: the chair announces one ("Gestatten Sie eine Zwischenfrage?"), the
    # questioner gets a header, and in many protocols the speaker answers after "- " with no header.
    zq = {"asked": False, "speaker": None, "q": None, "words": 0}
    by_name = {}                                       # last speaker dict per name, for CONT

    def flush():
        txt = dehyphen(body)
        if cur and txt:
            if not cur["Chair"] and ATTENDANCE.match(txt):   # an attendance list read as a speech (Rheinland-Pfalz): not speech
                rows.append({"Chair": True, "Party": "[]", "Name": cur["Name"], "Gov": False, "Interjection": False, "Speech": txt})
                return body.clear()
            rows.append({**cur, "Interjection": False, "Speech": txt})
            if cur["Chair"]:                           # every chair turn restarts the question logic
                zq["asked"], zq["q"] = bool(ZQ.search(txt)), None
            elif zq["q"] is cur:
                zq["words"] += len(txt.split())
        body.clear()

    def close_paren():
        rows.append({"Chair": False, "Party": "[]", "Name": "", "Interjection": True, "Gov": False,
                     "Speech": SOFT.sub("", " ".join(paren))})
        paren.clear()

    for li, l in enumerate(lines):
        if started and END.search(l):
            break
        m = spk.match(l) if ". ." not in l and not TOC_ELLIPSIS.search(l) else None   # "…" alone is speech (MV, NRW, Hamburg)
        if m and m["mp"] and NOT_A_NAME.search(m["mp"]):  # "Antrag der Fraktion DIE LINKE:" (Hamburg votes)
            m = None
        if m and l[:1].islower() and not PARTICLE_NAME.match(l):   # lower case = text ("von Boris Rhein (CDU): ..."), except "von Ammon, Staatssekretär:"
            m = None
        rb = RAPPORTEUR.match(l) if not m and depth == 0 and started and ". ." not in l else None
        if rb:                                       # "Abg. Wagner (CDU), Berichterstatter:" = committee report, not party speech
            flush(); cur = {"Chair": True, "Party": "[]", "Name": rb["name"], "Gov": False, "Rapporteur": True}; zq["q"] = None
            if rb["rest"]:
                body.append(rb["rest"])
            continue
        k = CONT.match(l) if not m and depth == 0 and started else None
        if k and k["name"] in by_name and by_name[k["name"]] is not cur:
            flush(); cur = by_name[k["name"]]; zq["q"] = None
            if k["rest"]:
                body.append(k["rest"])
            continue
        if m and depth > 0 and (not c["inline"] or m["chair"]   # unclosed "(" in the protocol: a speaker
                                or (not m["rest"] and not any(cl in x for x in lines[li + 1:li + 5]))):
            close_paren(); depth = 0                 # line ends the interjection; where speech starts on the
                                                     # header line (inline) only a chair line is safe to trust, or a
                                                     # bare header whose next four lines never close the bracket
                                                     # ("Christian Goiny (CDU):", Berlin 17/54). A header inside a real
                                                     # interjection is closed within a line or two.
        if m and depth == 0:
            started = True
            flush()
            prev = cur
            if m["mp"]:
                name = m["mp"]
                if ")" in name and "Abg." in name:            # "X, CDU: Zuruf!) Abg. Daniel Köbler" (Rheinland-Pfalz): keep the last name
                    name = name.rsplit("Abg.", 1)[1].strip()
                cur = {"Chair": False, "Party": c["party"][m["party"]], "Name": name, "Gov": False}
            elif m["chair"]:
                cur = {"Chair": True, "Party": "[]", "Name": m["cname"], "Gov": False}
            else:
                cur = {"Chair": False, "Party": "['other']", "Name": m["gname"], "Gov": True}
            if not cur["Chair"]:
                by_name[cur["Name"]] = cur
                if zq["asked"] and zq["speaker"] and cur["Name"] != zq["speaker"]["Name"]:
                    zq["q"], zq["asked"], zq["words"] = cur, False, 0   # the questioner is speaking
                elif zq["q"] is None or cur["Name"] != zq["q"]["Name"]:
                    zq["speaker"], zq["q"] = cur, None
            if c["inline"] and m["rest"]:
                body.append(m["rest"])
            continue
        if not started:
            continue
        rn = RUNNING.match(l) if depth == 0 and cur and not cur["Chair"] else None
        if rn and plain(rn["name"]) == plain(cur["Name"]):
            continue
        if depth == 0 and l.startswith(o):            # interjection block, may span lines
            flush()
        if depth > 0 or l.startswith(o):
            paren.append(l)
            depth += l.count(o) - l.count(cl)
            if depth <= 0 or len(paren) >= 8:         # interjections are short; cap runaways
                depth = 0
                close_paren()
            continue
        if (zq["q"] is cur and DASH.match(l) and zq["speaker"]
                and (not body or body[-1].rstrip().endswith(("?", ".", "!")))   # not a dash mid-sentence
                and 3 <= zq["words"] + len(" ".join(body).split()) <= 200):   # speaker resumes after the question
            flush(); cur = zq["speaker"]; zq["q"] = None
            l = DASH.sub("", l)
        body.append(l)
    flush()
    return rows


def plain(name: str) -> str:
    return " ".join(w for w in str(name).split() if w not in ("Dr.", "Prof.", "Professor", "Professorin", "Frau")).lower()


def roster(state: str, term: int, folder: Path) -> dict:
    """Name -> SpeakGer party label for MPs of this term, keyed by full and by last name."""
    mp = pd.read_csv(folder / "all_mps_mapping.csv")
    meta = pd.read_csv(folder / "all_mps_meta.csv", sep=";", usecols=["MPID", "Name"])
    mp["MPID"], meta["MPID"] = pd.to_numeric(mp.MPID, errors="coerce"), pd.to_numeric(meta.MPID, errors="coerce")
    r = mp[(mp.State == state) & (mp.Period == term)].merge(meta, on="MPID")
    out = {plain(n): f"['{p}']" for n, p in zip(r.Name, r.Party)}
    last = pd.Series([plain(n).split()[-1] for n in r.Name])
    for n, p in zip(r.Name, r.Party):                    # Bremen names speakers by surname only
        if (last == plain(n).split()[-1]).sum() == 1:
            out.setdefault(plain(n).split()[-1], f"['{p}']")
    return out


def build(state: str, term: int, sessions: list[int], folder: Path, extra: dict | None = None) -> pd.DataFrame:
    party_of = roster(state, term + STATES[state].get("period_offset", 0), folder)
    dates = pd.read_csv(SPEC / "session_dates_official.csv")
    dates = dates[(dates.state == state) & (dates.term == term)].set_index("session").date
    # Dates for single sessions outside that table (adding them there would re-date every
    # session in between, see speakger.official_dates).
    dates = dates.combine_first(pd.Series(extra or {}, dtype=object))   # official date wins
    out = []
    for s in sessions:
        try:
            p = pdf(state, term, s, dates.get(s))
        except Exception as e:                          # a few protocols 404 (see session dates)
            print(f"session {s}: no protocol ({e})", flush=True); continue
        r = pd.DataFrame(parse(text(p, STATES[state]["top"]), state, term))
        if r.empty:
            print(f"session {s}: nothing parsed", flush=True); continue
        # Only government members: an MP whose header says BMV, NPD, SSW ... keeps "other" even if
        # SpeakGer lists them under a later party (Manthei: BMV in 2018, CDU from 2019).
        gov = (r.Party == "['other']") & r.Gov.fillna(False).astype(bool)
        r.loc[gov, "Party"] = [party_of.get(plain(n), "['other']") for n in r.Name[gov]]
        if "gov_party" in STATES[state]:
            cab = {plain(k): f"['{v.lower()}']" for k, v in
                   json.load(open(STATES[state]["gov_party"]))["party"].items()}
            gov = r.Party == "['other']"
            r.loc[gov, "Party"] = [cab.get(plain(n), "['other']") for n in r.Name[gov]]
        fl = STATES[state].get("fraktionslos_named", {}).get(term, {})
        if fl:
            m = r.Party == "['fraktionslos']"
            r.loc[m, "Party"] = [fl.get(plain(n), "['fraktionslos']") for n in r.Name[m]]
        named = STATES[state].get("gov_named", {}).get(term, {})
        open_gov = (r.Party == "['other']") & r.Gov.fillna(False).astype(bool)   # NPD MPs are 'other' too
        if named:
            r.loc[open_gov, "Party"] = [named.get(plain(n), "['other']") for n in r.Name[open_gov]]
        default = STATES[state].get("gov_default", {}).get(term)
        if default:
            r.loc[(r.Party == "['other']") & r.Gov.fillna(False).astype(bool), "Party"] = default
        r.insert(0, "Period", term + STATES[state].get("period_offset", 0)); r.insert(1, "Session", s); r.insert(2, "Date", dates.get(s))
        out.append(r)
        print(f"session {s}: {len(r)} rows, {int((~r.Interjection & ~r.Chair).sum())} speech segments", flush=True)
    d = pd.concat(out, ignore_index=True)
    d["MPID"], d["Constituency"] = pd.NA, pd.NA      # name kept in Name; MPID not needed downstream
    d["Gov"] = d.Gov.fillna(False).astype(bool)     # a government member speaking in that role
    return d[["Period", "Session", "Date", "Chair", "Interjection", "MPID", "Party", "Constituency",
              "Speech", "Name", "Gov"]]


def rng(s: str) -> list[int]:
    a, b = s.split("-")
    return list(range(int(a), int(b) + 1))


def compare(mine: pd.DataFrame, sg: pd.DataFrame) -> pd.DataFrame:
    out = {}
    for name, d in (("rebuilt", mine), ("SpeakGer", sg)):
        u = d[(d.Chair == False) & (d.Interjection == False)]
        w = u.Speech.fillna("").str.split().str.len()
        out[name] = pd.DataFrame({"segments": u.groupby("Party").size(),
                                  ">=300": u[w >= 300].groupby("Party").size(),
                                  "words": w.groupby(u.Party).sum()})
    return pd.concat(out, axis=1).fillna(0).astype(int)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state", choices=sorted(STATES))
    ap.add_argument("--term", type=int, required=True)
    ap.add_argument("--sessions", help="range to rebuild, e.g. 40-86")
    ap.add_argument("--validate", help="session range SpeakGer got right, e.g. 30-39")
    ap.add_argument("--dates", help="session=YYYY-MM-DD,... for sessions missing from session_dates_official.csv")
    ap.add_argument("--speakger-dir", type=Path, default=SPEAKGER,
                    help="folder with the SpeakGer state file (for --validate) and the MP roster")
    a = ap.parse_args()
    extra = {int(k): v for k, v in (x.split("=") for x in a.dates.split(","))} if a.dates else {}
    if a.validate:
        mine = build(a.state, a.term, rng(a.validate), a.speakger_dir, extra)
        sg = pd.concat(ch[(pd.to_numeric(ch.Period, errors="coerce") == a.term + STATES[a.state].get("period_offset", 0))
                          & pd.to_numeric(ch.Session, errors="coerce").isin(rng(a.validate))]
                       for ch in pd.read_csv(a.speakger_dir / f"{a.state}.csv", chunksize=300_000, low_memory=False))
        print(compare(mine, sg).to_string())
    if a.sessions:
        d = build(a.state, a.term, rng(a.sessions), a.speakger_dir, extra)
        out = PIPELINE / "data" / "rebuilt" / f"{a.state}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():                                 # merge: replace only these (term, session)s
            old = pd.read_csv(out, low_memory=False)
            keep = ~(old.Period.eq(a.term + STATES[a.state].get("period_offset", 0)) & old.Session.isin(d.Session.unique()))
            d = pd.concat([old[keep], d], ignore_index=True)
        d.sort_values(["Period", "Session"], kind="stable").to_csv(out, index=False)
        print(f"wrote {len(d)} rows to {out}")


if __name__ == "__main__":
    t = parse(["Präsident Max Mustermann:", "Ich eröffne.", "Abg. Anna Muster, CDU:", "Text eins",
               "(Abg. Dr. Karl Beispiel, BÜNDNIS", "90/DIE GRÜNEN: Quatsch!)", "Text zwei",
               "Abg. Dr. Karl Beispiel, BÜNDNIS 90/DIE", "GRÜNEN:", "Antwort",
               "Otto Beispielmann, Minister des Innern und für Sport:", "Antwort Regierung"], "Rheinland-Pfalz")
    assert [(r["Party"], r["Interjection"], r["Speech"]) for r in t] == [
        ("[]", False, "Ich eröffne."), ("['cdu']", False, "Text eins"),
        ("[]", True, "(Abg. Dr. Karl Beispiel, BÜNDNIS 90/DIE GRÜNEN: Quatsch!)"),
        ("['cdu']", False, "Text zwei"), (GRUENE, False, "Antwort"),
        ("['other']", False, "Antwort Regierung")], t
    t = parse(["Präsident Muster: Als nächster Redner", "Abg.", "Böhmann (CDU): Sehr geehrter Herr",
               "Präsident!", "(Beifall bei der CDU)", "Weiter.", "Bürgermeisterin Beispiel: Antwort."], "Bremen")
    assert [(r["Party"], r["Name"], r["Speech"]) for r in t] == [
        ("[]", "Muster", "Als nächster Redner"), ("['cdu']", "Böhmann", "Sehr geehrter Herr Präsident!"),
        ("[]", "", "(Beifall bei der CDU)"), ("['cdu']", "Böhmann", "Weiter."),
        ("['other']", "Beispiel", "Antwort.")], t
    t = parse(["Präsident Max Mustermann:", "Bitte.", "Hans-Peter Muster (LINKE):", "Herr Präsident!",
               "Dr. Paul Beispiel, Kultusminister:", "Antwort."], "Niedersachsen")
    assert [(r["Party"], r["Name"]) for r in t] == [
        ("[]", "Max Mustermann"), (LINKE, "Hans-Peter Muster"), ("['other']", "Dr. Paul Beispiel")], t
    main()

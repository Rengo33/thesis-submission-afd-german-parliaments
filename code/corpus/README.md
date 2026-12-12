# Building the corpora (Section 3.2, Appendices on data construction and on the federal parliament)

These scripts turn the official plenary records into the speech corpora that are scored. They are documented, not
rerunnable from the deposit: they need the records themselves (about 4.1 GB of state parliament PDFs to March 2020 alone, the federal
corpora), SpeakGer and StateParl 2.0, and they write speech text. The deposit holds what came out of them, without text
and names (`data/prepare_deposit.py`, `data/prepare/data.py`).

Paths are given as arguments or as environment variables: `THESIS_WORK` (working data, default `~/thesis-data`), `EXT_DIR` (working folder of the
state build from April 2020: PDFs under `raw/`, index, logs), `STATEPARL_DIR` (StateParl 2.0 files: `protocols.csv`,
`party_words_2020_2023.csv`, `paragraphs_2020_2023.csv.gz`), `SPEAKGER_DIR` (SpeakGer CSVs), `BT_DIR` (working folder of
the federal build), `CPPBT_CSV` (CPP-BT, version of 17 January 2026), `CORPUS_CACHE` (parse cache of the state build to
March 2020).

## Layout

```
src/              parser and cleaning, shared by both state builds
  config.py                  paths (outputs to code/corpus/data/, build inputs in spec/)
  rebuild_protocols.py       PDF -> text in reading order -> speaker turns and interjections, rules per state and term
  rebuild_window.py          one state, 2009 to March 2020: parse every sitting, accept it against SpeakGer (75 % of the
                             words, no party with 5 % of the words lost), otherwise keep the SpeakGer sitting
  ext_rebuild.py             one state, April 2020 to November 2026: every sitting from the PDFs (no SpeakGer)
  speakger.py                SpeakGer state files read with the known repairs (official dates, rebuilt sittings)
  join_jev.py                uncertain SpeakGer joins judged by the decision model (172 labelled joins, Appendix)
  parldok_index.py           sitting indexes of the ParlDok states (Hamburg, Mecklenburg-Vorpommern)
  validation_corpus_audit.py turns per sitting into the cache, with the audit columns
  clean_corpus.py            flags (merged speakers, self-reference, table of contents, duplicates), 100-word cut,
                             entry quarter, analysis_ok
  build_cabinet_roster.py    candidates and matches for government speakers named only by office (cabinet lists, Wikidata)
  apply_cabinet_roster.py    role and party of government members, analysis_ok_incl_gov, robust_short_50_99
spec/             build-only inputs: official sitting dates, ParlDok indexes, Bavarian cabinet parties 2018-2023, the
                  AfD's first sittings, hand exclusions (the coalition timelines are in spec/ of the repository)
state_2009_2020/  the corpus to March 2020
state_2020_2026/  the corpus from April 2020
checks/           comparison with StateParl 2.0 (Table 17, Section 3.2) and row audit
federal/          the federal corpus, 2009 to November 2026
```

## State parliaments, January 2009 to March 2020

The corpus is built twice from the same PDFs: a first build, whose cache, speaker list and scoring set are kept
(`cache_backup_v5_2`, `meta_v5_2.csv.gz`), and a second build in which every state is parsed again. The second build
keeps the first build's 50-99-word sample and writes the speeches with new text to a separate scoring input. It needs the PDFs, the parse cache
of the first build and the SpeakGer join decisions.

1. `state_2009_2020/1_reparse.sh [--build]`: every state parsed again from the PDFs (`src/rebuild_window.py <state>
   --reparse`), four states at a time; after each state `interim_check.py` compares the rows with the first build's
   cache (new names, names that are not names, shifts in party word shares). `--build` continues with step 2.
2. `state_2009_2020/2_build.sh`: `validation_corpus_audit.py` (cache, then rebuild), then `clean_corpus.py --joins-jev`
   with the Jev join decisions of the SpeakGer fallback sittings. Output: `corpus_clean_v5_3_mps/` (government members not
   yet assigned).
3. `state_2009_2020/3_finish.py <first build dir> <corpus_clean_v5_3_mps dir> <out dir> <apply_cabinet_roster.py>`:
   government members get role and party with the given roster script and its speaker list; `robust_short_50_99` is
   carried over from the first build by speech id; comparison with the first build per state; scoring input
   `jev_input_full_v5_3.csv.gz`.
4. `state_2009_2020/4_patch.py <corpus dir>`: two corrections without a rebuild: the party of government speakers whose
   name is not in the first build's speaker list (spelling variants, Berlin state secretaries), and the Bavarian page
   headers of terms 16 and 17 removed from the text (speech ids and the length flags follow). Both scoring inputs are
   written again: `jev_input_full_v5_3.csv.gz` (scoring set) and `jev_input_new_v5_3.csv.gz` (speeches not in the
   first build's scoring set).

Selection rules (Section 3.2): 100 words or more (`MIN_WORDS` in `clean_corpus.py` and `apply_cabinet_roster.py`), the
eight party groups, government members flagged, the two attribution flags and duplicates out.

## State parliaments, April 2020 to November 2026

Needs a German IP address (some parliament sites block other addresses); run in `EXT_DIR`.

1. Records: `lt.py index` (sittings from StateParl to December 2023, then found by counting sitting numbers upwards),
   `lt.py fetch` (PDFs to `raw/<state>/<term>/<sitting>.pdf`), `sh_mirror.py` (Schleswig-Holstein 2020-2023 from the
   StateParl mirror), `gaps.py` (missing sitting numbers inside and at the ends of terms),
   `dates.py` (sitting date read from the first page, checked against StateParl and ParlDok).
2. `make_timeline.py <terms.csv> <out.json>`: `spec/state_timeline_2020_2026.json` (elections, first sittings, governments).
3. `build.sh`: `src/ext_rebuild.py build` (every sitting from the PDFs), `validation_corpus_audit.py`, `clean_corpus.py`,
   `build_cabinet_roster.py candidates` and `match` (timeline 2020-2026), `apply_cabinet_roster.py`. Output:
   `corpus_ext_2020_2026_v8`.
4. `checks.sh`: window and term columns; StateParl check to December 2023 (`checks/final_check.py`, `checks/sp_match.py`,
   `checks/sp_runs.py`), the flagged speeches with the PDF lines at each break (`pdf_breaks.py`), row audit.
5. `patch_text.py <speeches.csv.gz in> <speeches.csv.gz out>`: table-of-contents and attendance pages out of every
   analysis flag; the speaker's running name at the top of a page removed from the text.
6. `government_party.py <corpus dir> <lookup.csv>`, then `patch_government.py <corpus dir>`: the party of government speakers
   the roster left without one, from German Wikipedia (membership category or article intro); no party stated stays none.
7. Scoring input: `code/scoring/make_input_state_2020_2026.py <corpus dir>`.

## Federal parliament, January 2009 to November 2026

1. `federal/prepare_window_2013_2019.py <CPP-BT csv>`: the window 22 Oct 2013 to 2019 from CPP-BT (`bt_input_v6_10.csv`):
   chair text cut (`chair_text.py`), interposed questions flagged, speakers left out (Table 20), government members from
   the roster `cabinet_parties_2013_2019.csv` (Datenhandbuch; 108 office periods of 107 persons), 50-99-word sample.
2. `federal/download.sh`: Open Discourse (Harvard Dataverse), the member records (MdB-Stammdaten) and the official XML
   records of the 21st term.
3. `federal/build_corpus.py`: Open Discourse to 21 Oct 2013 (segments joined by `od_merge.py`), CPP-BT to 15 Jan 2026,
   XML from 16 Jan 2026, each day from one source; the same rules as step 1; the party of government members from the
   member records, from the roster for 2013-2019 and by hand (`gov_party_manual.csv`) for the few who were not members of
   the federal parliament. Writes `bundestag_2009_2026_v1/speeches.csv.gz`, `scoring_input.csv` (main sample and 50-99-word
   sample without the speeches of the window input, matched by speech id). `federal/checks.py` then
   writes `checks/CHECKS.txt`: coverage, sample, role gaps, and the bridges between the sources where two overlap.

## Notes

- The cabinet speaker list (`data/cabinet_roster/speakers.csv`, written by `build_cabinet_roster.py match`) is a build
  output with names and is not included.
- Sittings: the build notes give 4,330 sittings to March 2020; the final corpus has contributions or interjections in
  4,329 of them. Including the 2,441 later sittings gives 6,770 in total.

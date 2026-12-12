"""Text-free records of the corpora for Section 3.2, Figure 4 and Appendix tables 19 and 20 (run once by the authors).

    THESIS_WORK=~/thesis-data THESIS_DATA=<deposit folder> python3 data/prepare/data.py

The scored tables of the deposit hold the speeches that were scored. Figure 4 and the text of Section 3.2 also count
what came before the selection rules: every sitting, every contribution and every interjection of the records. This
script reduces the corpora to those counts and writes three files into THESIS_DATA/data/, with no text and no names:

    contributions_state.csv.gz    one row per contribution in a state parliament, 2009-2026
    contributions_federal.csv.gz  one row per contribution in the federal parliament, 2009-2026
    sittings.csv.gz               one row per sitting: interjections recorded and interjections linked to a contribution

Inputs (THESIS_WORK): the cleaned state corpus to March 2020 (corpus_clean_v5_3/), the extension from April 2020
(corpus_ext_2020_2026_v8_1/; speeches_meta.csv.gz is speeches.csv.gz without the text and the names), the interjections
of both (interjections_ext/ holds those of the extension), and the federal corpus (bundestag_2009_2026_v1/, likewise
speeches_meta.csv.gz without text, names and interjection text).
"""
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA

WORK = Path(os.environ.get("THESIS_WORK", "~/thesis-data")).expanduser()
OUT = DATA / "data"
STATE_COLUMNS = ["state", "Period", "Session", "kind", "party", "role", "word_count", "event_quarter", "window",
                 "merge_flag", "self_reference_conflict", "duplicate_text", "analysis_ok_incl_gov"]
INTERJECTION_COLUMNS = ["state", "Period", "Session", "speech_id"]


def write(df, name):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    df.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"data/{name}: {len(df):,} rows, {path.stat().st_size / 1e6:.1f} MB")


def sittings(interjections, contributions, chamber):
    """Interjections per sitting; sittings with contributions but no interjection count with zero."""
    keys = ["corpus", "state", "Period", "Session"]
    per_sitting = interjections.assign(linked=interjections.speech_id.notna()).groupby(keys).agg(
        interjections=("linked", "size"), linked=("linked", "sum"))
    all_sittings = pd.concat([contributions[keys], interjections[keys]]).drop_duplicates().set_index(keys)
    return all_sittings.join(per_sitting).fillna(0).astype(int).reset_index().assign(chamber=chamber)


# State parliaments: the corpus to March 2020 and the extension from April 2020
# corpus: v5_3 = January 2009 to March 2020, ext_v8_1 = April 2020 to November 2026 (as in the scored tables)
state = pd.concat([
    pd.read_csv(WORK / "corpus_clean_v5_3/speeches.csv.gz", usecols=STATE_COLUMNS, low_memory=False).assign(corpus="v5_3"),
    pd.read_csv(WORK / "corpus_ext_2020_2026_v8_1/speeches_meta.csv.gz", usecols=STATE_COLUMNS, low_memory=False).assign(corpus="ext_v8_1"),
], ignore_index=True)
state_interjections = pd.concat([
    pd.read_csv(WORK / "corpus_clean_v5_3/interjections.csv.gz", usecols=INTERJECTION_COLUMNS, low_memory=False).assign(corpus="v5_3"),
    pd.read_csv(WORK / "interjections_ext/interjections.csv.gz", usecols=INTERJECTION_COLUMNS, low_memory=False).assign(corpus="ext_v8_1"),
], ignore_index=True)
state = state.rename(columns={"Period": "term", "Session": "sitting", "analysis_ok_incl_gov": "eligible"})
write(state, "contributions_state.csv.gz")

# Federal parliament: the reason a contribution is left out replaces the speaker's name and office
federal = pd.read_csv(WORK / "bundestag_2009_2026_v1/speeches_meta.csv.gz", low_memory=False)
unseated = federal.role.eq("mp") & federal.party.notna() & federal.speaker_ok.eq(0)   # a group with no seats in that term
federal["left_out"] = ""
federal.loc[federal.role.eq("presidium"), "left_out"] = "presidium"
federal.loc[federal.role.eq("other"), "left_out"] = "other role"
federal.loc[federal.role.eq("mp") & federal.party.isna(), "left_out"] = "no parliamentary group"
federal.loc[unseated, "left_out"] = "group not seated"
federal = federal[["speech_id", "source", "wp", "sitting", "date", "role", "role_source", "party", "left_out", "segment",
                   "main_sample", "robust_short_50_99", "scored_v6_10", "word_count", "orig_word_count", "chair_cut_words",
                   "chair_rule", "zq_request", "zq_opens"]]
write(federal, "contributions_federal.csv.gz")
federal_interjections = pd.read_csv(WORK / "bundestag_2009_2026_v1/interjections.csv.gz", usecols=["Period", "Session", "speech_id"], low_memory=False)
federal_interjections = federal_interjections.assign(state="Bundestag", corpus="federal")
federal_keys = federal.rename(columns={"wp": "Period", "sitting": "Session"}).assign(state="Bundestag", corpus="federal")

state_keys = state.rename(columns={"term": "Period", "sitting": "Session"})
write(pd.concat([sittings(state_interjections, state_keys, "state"), sittings(federal_interjections, federal_keys, "federal")])
      .rename(columns={"Period": "term", "Session": "sitting"})[["chamber", "corpus", "state", "term", "sitting", "interjections", "linked"]],
      "sittings.csv.gz")

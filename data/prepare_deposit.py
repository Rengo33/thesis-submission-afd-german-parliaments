"""Build the data deposit from the authors' working files (run once by the authors; readers use get_data.sh instead).

    THESIS_WORK=~/thesis-data THESIS_DATA=<deposit folder> python3 data/prepare_deposit.py

The deposit holds no speech text and no names: state speaker numbers approximate identity using state, party and
cleaned name. Federal speaker numbers use the source identifier.
"""
import sys
from pathlib import Path

import os
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA

WORK = Path(os.environ.get("THESIS_WORK", "~/thesis-data")).expanduser()


def speaker_ids(keys):
    """One number per distinct key, in sorted order of the keys (so the numbering does not depend on row order)."""
    codes = {k: i + 1 for i, k in enumerate(sorted(set(k for k in keys if isinstance(k, str))))}
    return [codes.get(k) for k in keys]


# The records of these parliaments print speakers by surname only, so only the surname identifies a member there.
SURNAME_ONLY = {"Brandenburg", "Bremen", "Rheinland-Pfalz", "Saarland", "Sachsen-Anhalt", "Thüringen"}
TITLES = r"\b(Prof|Dr|Dipl|Ing|med|habil|rer|nat|jur|phil|Abg|Frau|Herr|Abgeordneter?|MdL)\b\.?"


def clean_name(name, state):
    """The name as the records print it, without titles, brackets and punctuation (surname only where noted above)."""
    n = (name.fillna("").str.replace(r"\(.*?\)", "", regex=True).str.replace(TITLES, "", regex=True)
         .str.replace(r"[^\w\- ]", " ", regex=True).str.replace(r"\s+", " ", regex=True).str.strip())
    n = n.where(~state.isin(SURNAME_ONLY), n.str.split().str[-1])
    return n.where(n != "")


def write(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"{path.relative_to(DATA)}: {len(df):,} rows, {path.stat().st_size / 1e6:.1f} MB")


# State parliaments: speaker names come from the corpus metadata (2009 to March 2020) and the extension (from April 2020).
src = WORK / "landtag_2009_2026_scored"
speech = pd.read_csv(src / "speech.csv.gz", low_memory=False)
names = pd.concat([
    pd.read_csv(WORK / "corpus_clean_v5_3/meta_v5_3.csv.gz", usecols=["speech_id", "speaker_name"]),
    pd.read_csv(WORK / "savant/names_ext_all.csv.gz", usecols=["speech_id", "speaker_name"]),
]).drop_duplicates("speech_id").set_index("speech_id").speaker_name
key = speech.state + "|" + speech.party + "|" + clean_name(speech.speech_id.map(names), speech.state)
speech.insert(1, "speaker", pd.array(speaker_ids(list(key)), dtype="Int64"))
print("state speeches without a speaker:", int(speech.speaker.isna().sum()))
write(speech, DATA / "state/speech.csv.gz")
write(pd.read_csv(src / "pair.csv.gz", low_memory=False), DATA / "state/pair.csv.gz")

# Federal parliament: the scored table carries names and interjection text; both are dropped.
src = WORK / "bundestag_2009_2026_scored"
speech = pd.read_csv(src / "speech.csv.gz", low_memory=False)
speech.insert(1, "speaker", pd.array(speaker_ids(list(speech.redner_id.astype("string"))), dtype="Int64"))
speech = speech.drop(columns=["redner_id", "redner_vorname", "redner_nachname", "redner_rolle", "kommentare"])
write(speech, DATA / "federal/speech.csv.gz")
write(pd.read_csv(src / "pair.csv.gz", low_memory=False), DATA / "federal/pair.csv.gz")

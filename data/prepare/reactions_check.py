"""The data of the check on the reactions in the chamber (Section 3.4.4), without the text of the stage directions.

    THESIS_WORK=~/thesis-data python3 data/prepare/reactions_check.py

Writes THESIS_DATA/validation/:

    reactions_parser_check.csv   one row per stage direction and party named in it: state, kind (applause or hostile),
                                 party, rules_found (the counting rules found this reaction from the party),
                                 speaker_own_party, p_model (the decision model's probability that the party reacts so)
    interjections_check.csv      200 interjections with a named party drawn at random from the state records to March
                                 2020 and read one by one: state, date, assigned_party, correct, error
"""
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA

WORK = Path(os.environ.get("THESIS_WORK", "~/thesis-data")).expanduser() / "validierung"
OUT = DATA / "validation"
OUT.mkdir(parents=True, exist_ok=True)

parser = pd.read_csv(WORK / "reactions_check/parser_check_answers.csv.gz")
parser.drop(columns="item").to_csv(OUT / "reactions_parser_check.csv", index=False)

# The three wrong assignments found on reading (row numbers of the drawn sample).
ERRORS = {28: "names the party the interjection is addressed to", 90: "names the party the interjection is addressed to",
          193: "title of a motion, not an interjection"}
sample = pd.read_csv(WORK / "zwischenrufe_check_2026-12-08/heckle_sample.csv")
check = sample[["state", "date", "source"]].rename(columns={"source": "assigned_party"})
check["correct"] = ~check.index.isin(list(ERRORS))
check["error"] = check.index.map(ERRORS).fillna("")
check.to_csv(OUT / "interjections_check.csv", index=False)
print(f"{len(parser):,} parser-check answers, {len(check)} interjections read ({check.correct.sum()} correct)")

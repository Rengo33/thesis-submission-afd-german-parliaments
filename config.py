"""Paths and the decision rules of the thesis, in one place.

Every script imports this module. Set THESIS_DATA to the folder that data/get_data.sh filled (default: data/ in this
repository) and THESIS_OUT to where figures and tables are written (default: out/).
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("THESIS_DATA", ROOT / "data")).expanduser()
OUT = Path(os.environ.get("THESIS_OUT", ROOT / "out")).expanduser()
SPEC = ROOT / "spec"
DB = OUT / "analysis.sqlite"           # built by code/build_db.py

# Cutoffs on the decision model's probabilities (Section 3.4.2): an answer counts as yes at or above the cutoff.
CUT_CRITICISM = 0.50                   # any of the six forms of criticism (Table 7)
CUT_HOSTILE = 0.45                     # hostile tone
CUT_PERSONAL = 0.55                    # personal criticism
CUT_LEFT_RIGHT = 0.90                  # speech takes a clear left-right position
CUT_IMMIGRATION = 0.70                 # speech takes a clear position on immigration
CUT_DEMOCRATIC_BOUNDARY = 0.50         # speech sets the democratic parties apart from extremists
CUT_PRAISE = 0.50

# The six forms of criticism; delegitimisation was asked but is not part of the measure (Section 3.3).
FORMS = ["policy_criticism", "performance_criticism", "integrity_accusation", "insult", "ridicule", "personal_abuse"]

ESTABLISHED = ["CDU", "SPD", "GRUENE", "LINKE", "FDP", "FW"]   # CDU includes the CSU
FOUR = ["CDU", "SPD", "GRUENE", "LINKE"]                       # seated in all sixteen state parliaments
EAST = {"Brandenburg", "Mecklenburg-Vorpommern", "Sachsen", "Sachsen-Anhalt", "Thüringen"}
AFD_LEFT = {"Schleswig-Holstein": "2022-06-07", "Bremen": "2023-07-05"}   # AfD no longer seated from this date

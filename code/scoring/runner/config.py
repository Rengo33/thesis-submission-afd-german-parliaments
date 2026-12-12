"""Paths and request layout of the runner (extract.py).

The question files of the thesis (spec/questions_v6_10_*.json, spec/questions_v6_11_*.json) list a pattern for every
party (targets.named_patterns). With such a file, extract.py replaces REQUESTS below by one request per speech,
"all_blind": every question, the speech text as the only input, and the questions on a party only for the parties the
speech names. REQUESTS, GROUPS and STATE_PROFILES below are the layout for question files without named_patterns, which
the thesis does not use.
"""
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent.parent
SPEC = PIPELINE / "spec"
FINAL = PIPELINE / "data" / "final"          # default output folder; the run scripts pass --out

FINAL.mkdir(parents=True, exist_ok=True)


# Question groups, selected from the compiled question map by key prefix.
GROUPS = {
    "positions":    ("topic__",),         # addressed, gate, salience, position
    "targets":      ("target__",),        # named, hostility, kind per party
    "interjection": ("interjection__",),  # hostility of a single interjection
}

# Which fields of the input a request may see. "blinded" sees the speech text only.
STATE_PROFILES = {
    "blinded": ["speech"],
    "roster":  ["speech", "speakers_present", "previous_speaker_party", "governing_parties"],
    "heckle":  ["passage", "remark"],
}

# One entry per request. `unit` is the input it iterates over; `sample` caps how many units are scored (None = all).
REQUESTS = [
    {"name": "positions_blind",   "unit": "speech",       "state": "blinded", "groups": ["positions"],    "sample": None},
    {"name": "targets_roster",    "unit": "speech",       "state": "roster",  "groups": ["targets"],       "sample": None},
    {"name": "interjection_model","unit": "interjection", "state": "heckle",  "groups": ["interjection"],  "sample": None},
]

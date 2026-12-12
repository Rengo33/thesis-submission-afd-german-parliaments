"""Applause and interjections per speech and reacting party, from the stage directions of the records (Section 3.4.4).

    THESIS_WORK=~/thesis-data python3 data/prepare/reactions.py

Reads the interjection files of the working data (they hold the wording of the stage directions, which the deposit does
not) and the analysis database (config.DB, for the speeches, the parties seated and the governing parties). Writes
THESIS_DATA/reactions/reactions.csv.gz: one row per speech and seated reacting party with at least one reaction, columns
speech_id, reacting_party, applause, interjections (counts). No text and no names.

Rules (no scoring model involved):
- A stage direction is split at dashes into parts. A part is applause if it says Beifall, Applaus, Zustimmung or Bravo,
  an interjection if it records laughter, protest or unrest, or a call (Zuruf, Zwischenruf, or "Name [Party]: words").
  For a call only the part before the colon is read, so that a party named in the words does not count.
- A part counts for every party it names. Collective forms count for the parties they cover in that quarter: the
  coalition for the governing parties, the opposition for the other seated parties except the AfD, the whole house for
  every seated party except the AfD.
- Federal parliament: the last applause of a speech greets the next speaker and is dropped, unless the speaker's own
  party joins it (Appendix on the federal data).
- Seated in a quarter: a party with at least five speeches in the analysis set. Governing: in government for more than
  half of its speeches in that quarter.
"""
import os
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA, DB, ESTABLISHED

WORK = Path(os.environ.get("THESIS_WORK", "~/thesis-data")).expanduser()
STATE_FILES = ["corpus_clean_v5_3/interjections.csv.gz", "interjections_ext/interjections.csv.gz"]
FEDERAL_FILES = ["savant/bt_kommentare.csv.gz", "bt_opendiscourse/bt_kommentare_od.csv.gz"]

PARTIES = [
    ("CDU", r"\bCDU\b|\bCSU\b|\bUnion\b"),
    ("SPD", r"\bSPD\b"),
    ("FDP", r"\bFDP\b|\bF\.D\.P\b|Freien? Demokraten"),
    ("GRUENE", r"GR[ÜU]NE|Gr[üu]ne|B[ÜU]NDNIS\s*90|B\s*90|Bündnis\s*90"),
    ("LINKE", r"LINKE|Linke|Linksfraktion|\bPDS\b"),
    ("AfD", r"\bAfD\b|\bAFD\b"),
    ("FW", r"FREIE[N]? WÄHLER|Freie[n]? Wähler|\bBVB\b"),
    ("GOV", r"Koalitionsfraktion|Regierungsfraktion|Regierungspartei|Koalition\b"),
    ("OPP", r"Oppositionsfraktion|Oppositionspartei|\bOpposition\b"),
    ("ALL", r"[Aa]llgemeiner Beifall|ganzen Hause?\b|gesamten Hause?\b|allen Fraktionen|Beifall im Hause?\b|allen Seiten"),
]
KINDS = [
    ("applause", r"Beifall|Applaus|Zustimmung|Bravo"),
    ("interjections", r"\bLachen\b|Gelächter"),
    ("interjections", r"Widerspruch|Oh[!\s]|Pfui|Buh|Protest|Unruhe"),
    ("call", r"Zuruf|Zwischenruf|:\s*\S"),
]


def parse(text):
    """Stage directions -> one row per part and party named: row (position in `text`), kind, party label."""
    # rejoin words hyphenated at a line break ("LIN- KEN"), but keep "SPD- und CDU-Fraktion"
    text = text.str.replace(r"(?<=[A-Za-zÄÖÜäöüß])- (?!und\b|oder\b|sowie\b|bzw)(?=[A-Za-zÄÖÜäöüß])", "", regex=True)
    parts = text.str.strip("()[] .").str.split(r"\s[–—−-]\s|\s[–—−]$", regex=True).explode().dropna()
    row = parts.index.values
    parts = parts.reset_index(drop=True)
    kind = pd.Series(None, index=parts.index, dtype=object)
    for name, rx in KINDS:
        kind = kind.where(kind.notna() | ~parts.str.contains(rx, regex=True), name)
    keep = kind.notna().values
    parts, kind, row = parts[keep], kind[keep], row[keep]
    who = parts.where(kind != "call", parts.str.split(":", n=1).str[0])
    kind = np.where(kind.values == "applause", "applause", "interjections")
    found = []
    for label, rx in PARTIES:
        hit = who.str.contains(rx, regex=True).values
        found.append(pd.DataFrame({"row": row[hit], "kind": kind[hit], "label": label}))
    return pd.concat(found, ignore_index=True)


def check_parse():
    r = parse(pd.Series(["(Beifall bei der CDU und der FDP/DVP)", "(Max Mustermann [CDU/CSU]: Bei der Linken!)",
                         "(Abg. Muster (SPD): Die CDU schläft! – Lachen bei den GRÜNEN)", "(Heiterkeit)",
                         "(Beifall bei der SPD sowie der Abg. Erika Muster- Beispiel [BÜNDNIS 90/DIE GRÜNEN])"]))
    expected = [(0, "applause", "CDU"), (0, "applause", "FDP"), (1, "interjections", "CDU"), (2, "interjections", "GRUENE"),
                (2, "interjections", "SPD"), (4, "applause", "GRUENE"), (4, "applause", "SPD")]
    assert sorted(zip(r.row, r.kind, r.label)) == expected


def stage_directions(speech_ids):
    """All stage directions of the analysed speeches: speech_id, text, last (the last one of a federal speech)."""
    state = pd.concat([pd.read_csv(WORK / f, usecols=["speech_id", "text"]) for f in STATE_FILES]).dropna()
    state["last"] = False
    federal = pd.concat([pd.read_csv(WORK / f, usecols=["speech_id", "kommentare"]) for f in FEDERAL_FILES]).dropna()
    federal["text"] = federal.kommentare.str.replace(r"\)\s*\|\s*\(|\)\s+\((?=[A-ZÄÖÜ])", ")\n(", regex=True).str.split("\n")
    federal = federal.explode("text")[["speech_id", "text"]]
    federal["last"] = ~federal.speech_id.duplicated(keep="last")
    found = pd.concat([state, federal])
    return found[found.speech_id.isin(speech_ids)].reset_index(drop=True)


def main():
    check_parse()
    speech = pd.read_sql("SELECT speech_id, chamber, state, year, quarter, party, in_gov FROM speech", sqlite3.connect(DB))
    speech = speech[speech.party.isin(ESTABLISHED + ["AfD"])].copy()
    speech["q"] = speech.year * 4 + speech.quarter - 1
    by_party = speech.groupby(["state", "q", "party"]).in_gov.agg(["mean", "size"]).query("size >= 5").reset_index()
    seated = by_party.groupby(["state", "q"]).party.agg(set).to_dict()
    governing = by_party[by_party["mean"] > 0.5].groupby(["state", "q"]).party.agg(set).to_dict()

    text = stage_directions(set(speech.speech_id))
    r = parse(text.text)
    r["speech_id"] = text.speech_id.values[r.row]
    r["last"] = text["last"].values[r.row]
    r = r.merge(speech[["speech_id", "state", "q", "party"]], on="speech_id")
    own = set(r.row[r["last"] & (r.label == r.party) & (r.kind == "applause")])
    r = r[~(r["last"] & (r.kind == "applause") & ~r.row.isin(own))]

    def covered(label, key):
        seat, gov = seated.get(key, set()), governing.get(key, set())
        if label == "GOV":
            return sorted(gov)
        if label == "OPP":
            return sorted(seat - gov - {"AfD"})
        if label == "ALL":
            return sorted(seat - {"AfD"})
        return [label]
    r["reacting_party"] = [covered(label, key) for label, key in zip(r.label, zip(r.state, r.q))]
    r = r.explode("reacting_party").dropna(subset=["reacting_party"]).drop_duplicates(["row", "kind", "reacting_party"])
    r = r[[p in seated.get(key, ()) for p, key in zip(r.reacting_party, zip(r.state, r.q))]]
    out = r.groupby(["speech_id", "reacting_party", "kind"]).size().unstack(fill_value=0).reset_index()
    out = out[["speech_id", "reacting_party", "applause", "interjections"]].sort_values(["speech_id", "reacting_party"])
    path = DATA / "reactions" / "reactions.csv.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"{path}: {len(out):,} rows, {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

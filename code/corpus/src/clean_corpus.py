#!/usr/bin/env python3
"""Clean speech turns and linked interjections from the audited corpus cache.

Input: a cache built by validation_corpus_audit.py (--from/--to, then --rebuild).
Output (CSV, gzip; 03_extract.py reads it with --speeches):
  speeches.csv.gz       one row per turn, cleaned text, quality flags, analysis_ok
  interjections.csv.gz  one row per interjection row, linked to the turn it interrupts

Cleaning steps per turn:
  1. Row split. A row that starts with a formal address (to the chair, a minister or an MP)
     and whose raw party or MPID differs from the row before starts a new segment. Segments
     whose raw party/MPID do not match the turn owner are dropped (a question, an answer,
     the end of the previous speech). If no segment matches, the turn is kept whole and
     flagged owner_unresolved.
  2. Page headers and footers left by the PDF conversion are removed.
  3. merge_flags.py runs on the cleaned text. Hits are not read by hand here; they leave
     the main analysis sample (analysis_ok) and stay in the file for a robustness check.

  python3 clean_corpus.py --cache ~/thesis-data/corpus_2009_2020q1_2026-11-12 --out ../data/corpus_clean_2026-11-12
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from build_validation_sample import quarter_index
from config import PIPELINE
from fix_speaker_labels import party_of, self_id
from incidents import classify, parse_parties, remark_of
from merge_flags import flags

FOCAL = {"CDU", "SPD", "GRUENE", "LINKE", "FDP", "AfD", "FW", "BSW"}   # FW: Bayern, Brandenburg (BVB/FW), Rheinland-Pfalz from 2021; BSW from 2024
MIN_WORDS = 100   # minimum turn length for analysis_ok; same value in apply_cabinet_roster.py
DID_START = "2013-07-01"
# Jev P(same speaker) below this splits a join. Gold set of 98 hand-read joins
# (data/join_gold_2026-11-12): address rule OR Jev < .45 gives accuracy .95, recall .95, precision .92.
JEV_CUT = 0.45
# Joins with the SAME raw MPID and party on both sides: Jev checked only pre-filtered candidates
# (chair row in between, or closing word before). Below .45 Jev mostly flagged a speaker answering
# a question (11 of 20 wrong); below .2 it was right in 17 of 20 (data/join_same_mp_2026-11-12).
# The raw MPID cannot tell the speakers apart there, so ownership flips at such a split.
JEV_CUT_SAME_MP = 0.2   # Sachsen entry 2014Q3 minus four quarters
START = re.compile(
    r"^[\s*–—-]*(?:\(Beitrag nicht autorisiert\)\s*)?"
    r"(?:(?:Sehr )?(?:geehrte[rn]?|[Vv]erehrte[rn]?|[Ll]iebe[rn]?|[Ww]erte[rn]?)\s+)?"
    r"(?:(?:Herr|Frau)\s+(?:Landtags|Vize|Alters)?[Pp]räsident"
    r"|(?:Herr|Frau)\s+(?:Staats)?[Mm]inister"
    r"|(?:Herr|Frau)\s+(?:Kollege|Kollegin|Abgeordnete[r]?|Dr\.\s)?\s*[A-ZÄÖÜ][\wäöüß-]+\s*[,!])")
# Running heads and footers from the PDF conversion, e.g.
# "Abgeordnetenhaus von Berlin 18. Wahlperiode Seite 1068 Plenarprotokoll 18/11 18. Mai 2017",
# "Landtag des Saarlandes - 16. Wahlperiode - 6. Sitzung am 20. September 2017",
# "1898 Landtag Brandenburg - 6 . Wahlperiode - Plenarprotokoll 6/20 - 16 . Dezember 2015".
MONTH = r"(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)"
TOC = re.compile(r"\.{8,}\s*\d{1,4}\b|(?:\. ){8,}|Anwesenheit Regierungstisch")   # table of contents: "Drucksache 16/730) ........ 1551";
# spaced leaders ". . . . ." and the attendance page (Rheinland-Pfalz)
HEADER = re.compile(
    r"(?:\b\d{1,4}\s+)?(?:Landtag|Abgeordnetenhaus|Bürgerschaft|Schleswig-Holsteinischer Landtag)"
    r"[\w ().-]{0,60}?\d{1,2}\s?\.\s?Wahlperiode[\w ./,–-]{0,80}?"
    r"(?:\d{1,2}(?:\s?\./\d{1,2})?\s?\.\s?" + MONTH + r"\s+\d{4}|\d{1,2}\.\d{1,2}\.\d{4})(?:\s+\d{1,4}\b)?")


def norm(text) -> str:
    return " ".join(str(text).split())


def canon(party: str) -> str:
    return "CDU" if party == "CSU" else party


def segments(rows: list, force: frozenset = frozenset(), toggle: frozenset = frozenset()) -> list[list]:
    """Split a turn's raw rows where a new speaker visibly starts (address plus a party/MPID
    change) or where Jev judged the join a speaker change (`force`, positions k of rows)."""
    out = [[rows[0]]]
    for k, (a, b) in enumerate(zip(rows, rows[1:]), start=1):
        changed = b.Party != a.Party or (a.MPID > 0 and b.MPID > 0 and a.MPID != b.MPID)
        if k in force or k in toggle or (changed and START.search(norm(b.Speech))):
            out.append([])
        out[-1].append(b)
    return out


def owns(seg: list, mpid: int, party: str) -> bool:
    """A segment starts with its speaker's own address, so its first row identifies the speaker.
    Later rows can alternate in a question-and-answer exchange and are not used."""
    first = seg[0]
    if first.MPID > 0 and mpid > 0:
        return first.MPID == mpid
    return canon(party_of(first.Party)) == party


def ownership(segs: list[list], flips: frozenset, mpid: int, party: str) -> list[bool]:
    """Owner flag per segment: first-row rule, except that a segment opened by a same-MPID Jev
    split (`flips`, row positions) belongs to the other side of the segment before it."""
    own, start = [], 0
    for i, sg in enumerate(segs):
        own.append(not own[-1] if i and start in flips else owns(sg, mpid, party))
        start += len(sg)
    return own


def clean_state(args):
    state, cache, entry, jev, flip = args
    cache = Path(cache)
    raw = pd.read_pickle(cache / f"{state}.pkl")
    raw = raw.set_index(["Period", "Session", "row_in_session"], drop=False).sort_index()
    R = {(r.Period, r.Session, r.row_in_session): r for r in raw.itertuples(index=False)}
    turns = pd.read_pickle(cache / f"{state}_turns.pkl")
    ledger = pd.read_pickle(cache / f"{state}_ledger.pkl")
    out = []
    owner_row = {}   # (Period, Session, row_in_session) -> unit, after the split
    for t in turns.itertuples():
        rows = [R[(t.Period, t.Session, i)] for i in json.loads(t.source_rows)]
        flips = flip.get(t.speech_id, frozenset())
        segs = segments(rows, jev.get(t.speech_id, frozenset()), flips)
        own = ownership(segs, flips, int(t.speaker_mpid), t.party)
        keep = [sg for sg, o in zip(segs, own) if o] if len(segs) > 1 else segs
        unresolved = not keep
        keep = keep or segs
        base = dict(state=state, Period=t.Period, Session=t.Session, date=str(t.date)[:10],
                    kind=t.kind, speaker_mpid=t.speaker_mpid, speaker_name=t.speaker_name, party=t.party,
                    party_basis=t.party_basis, identity_basis=t.identity_basis, issues=t.issues,
                    speaker_verified_in_call=t.speaker_verified_in_call, date_basis=t.date_basis,
                    orig_speech_id=t.speech_id, orig_word_count=t.word_count, split_segments=len(segs),
                    government=bool(getattr(t, "government", False) == True),
                    owner_unresolved=unresolved)
        units = [(str(t.turn_no), [r for s in keep for r in s], base)]
        # A segment that belongs to someone else becomes its own turn, identified by its raw rows
        # (SpeakGer MPID and party of its first row), since no chair call covers it.
        for k, s in enumerate(x for x in segs if x not in keep):
            units.append((f"{t.turn_no}s{k + 1}", s, dict(base, kind="split", speaker_mpid=int(s[0].MPID),
                          speaker_name="", party=canon(party_of(s[0].Party)), party_basis="split_raw_rows",
                          identity_basis="split_raw_rows", speaker_verified_in_call=False)))
        for unit, kept_rows, meta in units:
            for r in kept_rows:
                owner_row[(t.Period, t.Session, int(r.row_in_session))] = unit
            text = norm(" ".join(norm(r.Speech) for r in kept_rows if pd.notna(r.Speech)))
            n_raw = len(text.split())
            text, n_head = HEADER.subn(" ", text)
            text = norm(text)
            f = flags(text)
            out.append(dict(meta, unit=unit, turn_no=t.turn_no, split_dropped_words=t.word_count - n_raw if unit == str(t.turn_no) else 0,
                            headers_removed=n_head, merge_flag=bool(f),
                            merge_flag_kinds="|".join(re.sub("@.*", "", k) for k in f),
                            toc=bool(TOC.search(text)), source_rows=json.dumps([int(r.row_in_session) for r in kept_rows]),
                            text=text))
    d = pd.DataFrame(out)
    d["self_reference_party"] = d.text.map(self_id)
    d["self_reference_conflict"] = d.self_reference_party.notna() & (d.self_reference_party.replace({"CSU": "CDU"}) != d.party)
    d["word_count"] = d.text.str.split().str.len()
    d["speech_id"] = ["R" + hashlib.sha256(x.encode()).hexdigest()[:15].upper() for x in d.text]
    d["event_quarter"] = [quarter_index(x) - quarter_index(entry) for x in d.date]
    d["entry_date"] = entry
    d["window"] = (d.date >= DID_START).map({True: "did", False: "benchmark"})

    # Interjections: link to the turn whose rows surround them. A chair row between two rows
    # of the same turn keeps the link; an interjection between two different turns gets none.
    led = ledger.sort_values(["Period", "Session", "row_in_session"]).copy()
    led["owner"] = [owner_row.get((p, s, i)) for p, s, i in zip(led.Period, led.Session, led.row_in_session)]
    g = led.groupby(["Period", "Session"]).owner
    led["prev"], led["next"] = g.ffill(), g.bfill()
    spoken = led.role.isin(["speech", "question"])
    led["prev_role_spoken"] = spoken.where(led.role != "interjection").groupby(
        [led.Period, led.Session]).ffill().fillna(False).astype(bool)
    ij = led[led.role == "interjection"].copy()
    ij["unit"] = ij.prev.where(ij.prev_role_spoken | (ij.prev == ij.next))
    rr = raw.loc[list(zip(ij.Period, ij.Session, ij.row_in_session))]
    ij["text"] = [norm(x) for x in rr.Speech.values]
    ij["interrupter_mpid"] = rr.MPID.values
    ij["interrupter_parties"] = ["|".join(sorted({canon(party_of(f"['{p}']")) for p in parse_parties(str(x))}))
                                 for x in rr.Party.values]
    ij["type"] = ij.text.map(classify)
    ij["remark"] = ij.text.map(remark_of)
    ij["date"] = [str(x)[:10] for x in rr.Date.values]
    ij["state"] = state
    tk = d.set_index(["Period", "Session", "unit"])
    keys = [(p, s, n) if pd.notna(n) and (p, s, n) in tk.index else None for p, s, n in zip(ij.Period, ij.Session, ij.unit)]
    ij["speech_id"] = [tk.loc[k, "speech_id"] if k else None for k in keys]
    ij["target_party"] = [tk.loc[k, "party"] if k else None for k in keys]
    ij["target_mpid"] = [tk.loc[k, "speaker_mpid"] if k else None for k in keys]
    ij["interjection_id"] = [f"I{hashlib.sha256(f'{state}|{p}|{s}|{i}'.encode()).hexdigest()[:12].upper()}"
                             for p, s, i in zip(ij.Period, ij.Session, ij.row_in_session)]
    ij = ij[["interjection_id", "state", "Period", "Session", "date", "row_in_session", "unit", "speech_id",
             "target_party", "target_mpid", "interrupter_mpid", "interrupter_parties", "type", "remark", "text"]]
    counts = ij.dropna(subset=["speech_id"]).pivot_table(index="speech_id", columns="type", values="interjection_id",
                                                         aggfunc="count", fill_value=0).add_prefix("n_interj_")
    d = d.merge(counts, left_on="speech_id", right_index=True, how="left")
    return state, d, ij


def demo():
    """Self-check on synthetic rows: python3 clean_corpus.py --demo"""
    from collections import namedtuple
    Row = namedtuple("Row", "MPID Party Speech")
    own = Row(1, "['cdu']", "Herr Präsident! Meine Damen und Herren! Wir wollen das.")
    cont = Row(2, "['spd']", "und deshalb lehnen wir den Antrag ab.")   # page-break fragment, wrong MPID
    answer = Row(3, "['spd']", "Herr Kollege Müller, das sehe ich anders.")
    back = Row(1, "['cdu']", "Danke.")
    segs = segments([own, cont, answer, back])
    assert [len(x) for x in segs] == [2, 2], segs                       # split only at the address
    assert [len(x) for x in segments([own, cont, answer, back], frozenset({1}))] == [1, 1, 2]  # Jev split
    q = Row(1, "['cdu']", "Herr Minister, stimmt das?")                 # question filed under the minister's MPID
    assert owns(segs[0], 1, "CDU") and not owns(segs[1], 1, "CDU")      # first row decides
    assert owns([Row(0, "['csu']", "x")], 0, "CDU")                     # CSU counts as CDU
    q = Row(1, "['cdu']", "Herr Minister, stimmt das?")                 # question filed under the minister's MPID
    qs = segments([own, q, own], toggle=frozenset({1, 2}))
    assert ownership(qs, frozenset({1, 2}), 1, "CDU") == [True, False, True]  # owner, question, owner again
    h = "Wir wollen das. Landtag des Saarlandes - 16. Wahlperiode - 6. Sitzung am 20. September 2017 Deshalb"
    assert norm(HEADER.sub(" ", h)) == "Wir wollen das. Deshalb", HEADER.sub(" ", h)
    assert not HEADER.search("in der 16. Wahlperiode haben wir im Landtag beschlossen")
    assert TOC.search("Drucksache 16/730) ................ 1551")
    print("demo ok")


def main():
    if "--demo" in __import__("sys").argv:
        return demo()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--states", nargs="*")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--joins-jev", type=Path, help="join_jev.py output merged with uncertain_joins "
                    "(state, speech_id, join_no, p_same); joins with p_same < JEV_CUT are split")
    a = ap.parse_args()
    entries = {r["state"]: r["first_sitting"] for r in json.loads(
        (PIPELINE / "spec/afd_first_entry_register.json").read_text())["states"]}
    states = a.states or sorted(entries)
    excl = pd.read_csv(PIPELINE / "spec/validation_quality_exclusions_2026-11-11.csv")
    a.out.mkdir(parents=True, exist_ok=True)
    jev, flip = {}, {}
    if a.joins_jev:
        j = pd.read_csv(a.joins_jev)
        same = j.source.eq("same_mp_candidate") if "source" in j else pd.Series(False, index=j.index)
        for target, sel in ((jev, ~same & (j.p_same < JEV_CUT)), (flip, same & (j.p_same < JEV_CUT_SAME_MP))):
            for (st, sid), g in j[sel].groupby(["state", "speech_id"]):
                target.setdefault(st, {})[sid] = frozenset(int(k) for k in g.join_no)
    sp, ij = [], []
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for state, d, i in pool.map(clean_state, [(s, str(a.cache), entries[s], jev.get(s, {}), flip.get(s, {}))
                                                  for s in states]):
            print(state, len(d), "turns", len(i), "interjections", flush=True)
            sp.append(d); ij.append(i)
    d = pd.concat(sp, ignore_index=True)
    i = pd.concat(ij, ignore_index=True)
    d["hand_excluded"] = d.orig_speech_id.isin(excl.speech_id) | d.speech_id.isin(excl.speech_id)
    d["duplicate_text"] = d.duplicated("speech_id", keep=False)
    # Government members speaking in that role are not party speech (apply_cabinet_roster.py adds them in analysis_ok_incl_gov).
    def ok(min_words):
        return (d.kind.isin(["speech", "split"]) & ~d.toc & ~d.government & d.word_count.ge(min_words) & d.party.isin(FOCAL)
                & ~d.merge_flag & ~d.self_reference_conflict & ~d.owner_unresolved & ~d.hand_excluded
                & ~d.duplicated("speech_id"))
    d["analysis_ok"] = ok(MIN_WORDS)
    d["analysis_ok_300"] = ok(300)   # the same rule with 300 words, for comparison
    cols = [c for c in d.columns if c != "text"] + ["text"]
    d[cols].to_csv(a.out / "speeches.csv.gz", index=False)
    i.to_csv(a.out / "interjections.csv.gz", index=False)
    print(len(d), "turns,", int(d.analysis_ok.sum()), "analysis_ok;", len(i), "interjections,",
          int(i.speech_id.notna().sum()), "linked")


if __name__ == "__main__":
    main()

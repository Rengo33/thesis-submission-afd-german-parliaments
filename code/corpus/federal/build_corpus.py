"""Bundestag speech corpus 1 Jan 2009 to the last published sitting (2026), same rules as the window input (prepare_window_2013_2019.py).

  python3 build_corpus.py            (BT_DIR: working folder with raw/ from download.sh; CPPBT_CSV: the CPP-BT file;
                                      WINDOW_INPUT: the window input of prepare_window_2013_2019.py; THESIS_WORK: output)

Sources, by sitting date (one source per day, no overlap):
  2009-01-01 .. 2013-10-21  Open Discourse v4 (Richter et al., Harvard Dataverse doi:10.7910/DVN/FIKIBO). One row per
                            speaker segment; segments are joined into speeches by od_merge.merge (interposed questions
                            are their own rows, the answer goes back to the speech, chair text is never in a speech).
  2013-10-22 .. 2026-01-15  CPP-BT 2026-01-17 (Fobbe, Zenodo 18177196), as in prepare_window_2013_2019.py:
                            trailing chair text cut with chair_text.py, roles and parties as there.
  2026-01-16 ..             official XML protocols (dserver.bundestag.de/btp/21/<n>.xml), one row per <rede>; text =
                            the main speaker's paragraphs (chair text and interposed questions out, questions as their
                            own rows), the same unit as Open Discourse.
Party of government members: 2013-10-22..2019 from the roster cabinet_parties_2013_2019.csv (Datenhandbuch);
  otherwise the speaker's Bundestag group on that day from the MdB-Stammdaten, else gov_party_manual.csv (non-MdBs).
  The script stops and lists every government speaker it cannot place.
Writes OUT/speeches.csv.gz (every speech of every source, with flags; scored_v6_10 marks the speeches whose speech_id is in
the window input) and OUT/scoring_input.csv (main sample and 50-99-word sample without the window speeches).
Documentation: README.md of code/corpus.
"""
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from chair_text import chair_cut, zq_opens, zq_request  # noqa: E402
from od_merge import merge  # noqa: E402

W = Path(os.environ["BT_DIR"])
CPP = Path(os.environ["CPPBT_CSV"])
OD = W / "raw/opendiscourse/speeches.csv"
XMLDIR = W / "raw/xml/21"
STAMM = W / "raw/stammdaten/MDB_STAMMDATEN.XML"
V610 = Path(os.environ["WINDOW_INPUT"])
OUT = Path(os.environ.get("THESIS_WORK", Path.home() / "thesis-data")) / "bundestag_2009_2026_v1"
START, OD_END, CPP_END = "2009-01-01", "2013-10-21", "2026-01-15"
MIN_WORDS, SHORT_MIN = 100, 50
ENTRY_Q = pd.Period("2017Q4", freq="Q")

FRAKTION = {"CDU/CSU": "CDU", "SPD": "SPD", "BÜNDNIS 90/DIE GRÜNEN": "GRUENE", "Grüne": "GRUENE", "DIE LINKE": "LINKE",
            "DIE LINKE.": "LINKE", "Die Linke": "LINKE", "AfD": "AfD", "FDP": "FDP", "BSW": "BSW"}
OD_FACTION = {"0": "AfD", "3": "GRUENE", "4": "CDU", "6": "LINKE", "13": "FDP", "23": "SPD"}
SEATED = {16: {"CDU", "SPD", "FDP", "LINKE", "GRUENE"}, 17: {"CDU", "SPD", "FDP", "LINKE", "GRUENE"},
          18: {"CDU", "SPD", "LINKE", "GRUENE"}, 19: {"CDU", "SPD", "GRUENE", "LINKE", "AfD", "FDP"},
          20: {"CDU", "SPD", "GRUENE", "LINKE", "AfD", "FDP", "BSW"}, 21: {"CDU", "SPD", "GRUENE", "LINKE", "AfD"}}
# Parties in the federal government (start date of each composition; caretaker periods belong to the old one).
COALITIONS = [("2005-11-22", {"CDU", "SPD"}),            # Merkel I
              ("2009-10-28", {"CDU", "FDP"}),            # Merkel II
              ("2013-12-17", {"CDU", "SPD"}),            # Merkel III, IV
              ("2021-12-08", {"SPD", "GRUENE", "FDP"}),  # Scholz
              ("2024-11-07", {"SPD", "GRUENE"}),         # FDP ministers dismissed / resigned
              ("2025-05-06", {"CDU", "SPD"})]            # Merz
GOV_ROLE = re.compile(r"^(Bundeskanzler|Bundesminister|Staatsminister|Parl\. Staatssekretär|Parlamentarische[rn]? Staatssekretär)", re.I)
PRESIDIUM = re.compile(r"^(Präsident|Vizepräsident|Alterspräsident)(in)?(\s|$)", re.I)
ROLE_START = pd.Timestamp("2014-06-04")      # CPP-BT codes no roles before this day
FREE_VOTE_DAYS = {"2014-11-13", "2015-07-02", "2015-11-06", "2017-06-30", "2018-11-28", "2019-04-11", "2019-06-26"}

ws = lambda s: re.sub(r"\s+", " ", s.replace("\xa0", " ").replace("\xad", "")).strip() if isinstance(s, str) else ""
nfc = lambda s: unicodedata.normalize("NFC", s) if isinstance(s, str) else ""


# ---------------------------------------------------------------- Open Discourse
def load_od():
    parts = [c[(c.date >= START) & (c.date <= OD_END)] for c in pd.read_csv(OD, chunksize=100_000, dtype=str)]
    d = pd.concat(parts)
    d["id"] = d.id.astype(int)
    d = d.sort_values("id")
    d["txt"] = d.speechContent.fillna("").str.replace(r"\(\{\d+\}\)", " ", regex=True).map(ws)
    rows = []
    for (wp, sess), g in d.groupby(["electoralTerm", "session"], sort=False):
        segs = [dict(pid=r.politicianId if r.politicianId != "-1" else f"name:{r.firstName} {r.lastName}",
                     pres=r.positionShort == "Presidium of Parliament", txt=r.txt, date=r.date, wp=int(wp),
                     sitting=int(sess), seg_id=r.id, first=r.firstName, last=r.lastName, pos=r.positionShort,
                     poslong=r.positionLong, fac=r.factionId) for r in g.itertuples()]
        rows += merge(segs)
    o = pd.DataFrame(rows)
    gov = o.poslong.fillna("").str.match(r"(bundeskanzler|bundesminister|staatsminister(in)? (im|bei|für)|parl\. staatssekretär)")
    role = pd.Series("other", index=o.index)
    role[o.pos == "Member of Parliament"] = "mp"
    role[gov & o.pos.isin(["Minister", "Chancellor", "Secretary of State"])] = "government"
    return pd.DataFrame({
        "speech_id": "OD" + o.seg_id.astype(str), "source": "opendiscourse", "wp": o.wp, "sitting": o.sitting,
        "date": o.date, "text": o.txt, "orig_word_count": o.txt.str.split().str.len(), "chair_rule": None,
        "segment": o.segment, "to_record": 0, "kommentare": None, "redner_id": o.pid.where(~o.pid.str.startswith("name:")),
        "redner_vorname": o["first"].str.title(), "redner_nachname": o["last"].str.title(), "redner_rolle": o.poslong,
        "role": role, "role_source": "opendiscourse", "fraktion_party": o.fac.map(OD_FACTION),
        "fraktionslos": (o.fac == "16").astype(int)})


# ---------------------------------------------------------------- CPP-BT
def load_cpp():
    cols = ["rede_id", "wahlperiode", "sitzung_nr", "sitzung_datum", "rede_text", "rede_kommentare", "redner_id",
            "redner_vorname", "redner_nachname", "redner_fraktion", "redner_rolle_kurz", "redner_rolle_lang"]
    d = pd.read_csv(CPP, usecols=cols, dtype=str)
    d = d[(d.sitzung_datum > OD_END) & (d.sitzung_datum <= CPP_END)].copy()
    d["rede_text"] = d.rede_text.fillna("")
    d["seq"] = d.rede_id.str[-5:-2].astype(int)
    # speeches given to the record (Anlagen): after the last speech with a recorded interjection in the sitting
    lastkom = d[d.rede_kommentare.notna()].groupby(["wahlperiode", "sitzung_nr"]).seq.max().rename("lastkom")
    d = d.join(lastkom, on=["wahlperiode", "sitzung_nr"])
    to_record = (d.seq > d.lastkom.fillna(-1)).astype(int)
    orig = d.rede_text.str.split().str.len()
    cuts = [chair_cut(t.replace("\xa0", " ")) for t in d.rede_text]
    text = [t if c is None else t[:c].rstrip() for t, (c, _) in zip(d.rede_text, cuts)]
    clean = lambda s: re.sub(r"\s+", " ", s.replace("\xad", "").replace("B undes", "Bundes").replace("f ür", "für")).strip() if isinstance(s, str) else ""
    role_raw = [clean(l) or clean(k) for l, k in zip(d.redner_rolle_lang, d.redner_rolle_kurz)]
    return pd.DataFrame({
        "speech_id": d.rede_id, "source": "cppbt", "wp": d.wahlperiode.astype(int), "sitting": d.sitzung_nr.astype(int),
        "date": d.sitzung_datum, "text": text, "orig_word_count": orig, "chair_rule": [r for _, r in cuts],
        "segment": "main", "to_record": to_record, "kommentare": d.rede_kommentare, "redner_id": d.redner_id,
        "redner_vorname": d.redner_vorname, "redner_nachname": d.redner_nachname, "redner_rolle": role_raw,
        "role": None, "role_source": "cpp", "fraktion_party": d.redner_fraktion.map(FRAKTION),
        "fraktionslos": (d.redner_fraktion == "fraktionslos").astype(int)})


# ---------------------------------------------------------------- official XML
def load_xml():
    rows = []
    for f in sorted(XMLDIR.glob("21*.xml")):
        root = ET.parse(f).getroot()
        date = pd.to_datetime(root.get("sitzung-datum"), format="%d.%m.%Y").strftime("%Y-%m-%d")
        if date <= CPP_END:
            continue
        anl = {x.get("id") for a in root.iter("anlagen") for x in a.iter("rede")}
        for rede in root.iter("rede"):
            segs, cur, main_id, gap_chair = {}, None, None, False
            order, kom = [], []
            for el in rede:
                if el.tag == "name":
                    cur = None; continue
                if el.tag == "kommentar":
                    kom.append(ws("".join(el.itertext()))); continue
                if el.tag == "p" and el.get("klasse") == "redner":
                    r = el.find("redner"); cur = r.get("id"); main_id = main_id or cur
                    if cur not in segs:
                        n = r.find("name")
                        g = lambda t: ws(n.findtext(t)) if n is not None else ""
                        rl = n.find("rolle") if n is not None else None
                        segs[cur] = dict(txt=[], first=g("vorname"), last=g("nachname"), fraktion=g("fraktion"),
                                         rolle=ws(rl.findtext("rolle_lang")) if rl is not None else "")
                        order.append(cur)
                    continue
                if el.tag == "p" and cur is not None:
                    segs[cur]["txt"].append("".join(el.itertext()))
            for k, sid in enumerate(order):
                s = segs[sid]; t = ws(" ".join(s["txt"]))
                rows.append(dict(speech_id=rede.get("id") + ("" if sid == main_id else f"_q{k}"), source="xml", wp=21,
                                 sitting=int(root.get("sitzung-nr")), date=date, text=t,
                                 orig_word_count=len(t.split()), chair_rule=None,
                                 segment="main" if sid == main_id else "interposed",
                                 to_record=int(rede.get("id") in anl), kommentare=" ".join(kom) if sid == main_id else None,
                                 redner_id=sid, redner_vorname=s["first"], redner_nachname=s["last"],
                                 redner_rolle=s["rolle"], role=None, role_source="xml",
                                 fraktion_party=FRAKTION.get(s["fraktion"]), fraktionslos=int(s["fraktion"] == "fraktionslos")))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- MdB-Stammdaten: group on a given day
def stammdaten():
    def code(ins):
        for pat, p in [("Christlich", "CDU"), ("Sozialdemokrat", "SPD"), ("GRÜNE|Grüne", "GRUENE"), ("Wagenknecht|BSW", "BSW"),
                       ("LINKE|Linke|PDS", "LINKE"), ("Freie[n]? Demokrat|FDP", "FDP"), ("Alternative|AfD", "AfD")]:
            if re.search(pat, ins):
                return p
        return None                                   # fraktionslos and others
    dt = lambda s: pd.to_datetime(s, format="%d.%m.%Y") if s else None
    spans = {}
    for m in ET.parse(STAMM).getroot().iter("MDB"):
        i = m.findtext("ID")
        for wp in m.iter("WAHLPERIODE"):
            a, b = dt(wp.findtext("MDBWP_VON")), dt(wp.findtext("MDBWP_BIS")) or pd.Timestamp("2100-01-01")
            for ins in wp.iter("INSTITUTION"):
                if ins.findtext("INSART_LANG") != "Fraktion/Gruppe":
                    continue
                spans.setdefault(i, []).append((dt(ins.findtext("MDBINS_VON")) or a,
                                                dt(ins.findtext("MDBINS_BIS")) or b, code(ins.findtext("INS_LANG"))))
    return spans


def group_on(spans, i, date):
    t = pd.Timestamp(date)
    hits = [p for a, b, p in spans.get(i, []) if a <= t <= b]
    return hits[-1] if hits else "none_in_stammdaten" if i in spans else None


# ---------------------------------------------------------------- roster of the window input (CPP-BT 2013-10-22..2019)
def name_key(first, last):
    norm = lambda s: unicodedata.normalize("NFC", s if isinstance(s, str) else "").lower()
    toks = [t for t in (norm(first) + " " + norm(last)).split() if t not in {"von", "der", "de", "van"}]
    f = [t for t in norm(first).split() if t not in {"von", "der", "de", "van"}]
    return (f[0] if f else "", toks[-1] if toks else "")


def main():
    od, cpp, xm = load_od(), load_cpp(), load_xml()
    print(f"Open Discourse {len(od):,} | CPP-BT {len(cpp):,} | XML {len(xm):,}")
    d = pd.concat([od, cpp, xm], ignore_index=True)
    d["date_ts"] = pd.to_datetime(d.date)
    assert d.speech_id.is_unique, "duplicate speech_id"

    # roles of CPP-BT and XML rows (Open Discourse has its own)
    c = d.role.isna()
    rr = d.redner_rolle.fillna("")
    fed = rr.str.match(GOV_ROLE) & ~rr.str.contains(r"\(") & ~rr.isin(["Staatsminister", "Staatsministerin"])
    d.loc[c & (rr == ""), "role"] = "mp"
    d.loc[c & (rr != ""), "role"] = "other"
    d.loc[c & fed, "role"] = "government"
    d.loc[c & rr.str.match(PRESIDIUM), "role"] = "presidium"

    # CPP-BT role gaps up to 2019: the roster, as in prepare_window_2013_2019.py
    r = pd.read_csv(HERE / "cabinet_parties_2013_2019.csv", parse_dates=["from", "to"])
    r["key"] = [name_key(f, l) for f, l in zip(r.first_name, r.last_name)]
    party_of = r.groupby("key").party.first().to_dict()
    span_of = r.groupby("key")[["from", "to"]].apply(lambda g: list(zip(g["from"], g["to"]))).to_dict()
    jul = (d.source == "cppbt") & (d.date <= "2019-12-31")
    d["rkey"] = None
    d.loc[jul, "rkey"] = pd.Series([name_key(f, l) for f, l in zip(d.loc[jul, "redner_vorname"], d.loc[jul, "redner_nachname"])],
                                   index=d.index[jul])
    inoff = pd.Series([k is not None and k in span_of and any(a <= t <= b for a, b in span_of[k])
                       for k, t in zip(d.rkey, d.date_ts)], index=d.index)
    gap = jul & (d.role == "mp") & (rr == "") & ~d.date.isin(FREE_VOTE_DAYS) & inoff
    d.loc[gap, ["role", "role_source"]] = ["government", "roster"]

    # party
    d["party"] = d.fraktion_party
    g = d.role == "government"
    d.loc[g & jul, "party"] = d.loc[g & jul, "rkey"].map(lambda k: {"CSU": "CDU"}.get(party_of.get(k), party_of.get(k)))
    spans = stammdaten()
    rest = g & ~jul
    d.loc[rest, "party"] = [group_on(spans, i, t) if isinstance(i, str) else None for i, t in zip(d.loc[rest, "redner_id"], d.loc[rest, "date"])]
    man = pd.read_csv(HERE / "gov_party_manual.csv", dtype=str)
    full = (d.redner_vorname.fillna("") + " " + d.redner_nachname.fillna("")).str.replace(r"\s+", " ", regex=True)
    open_ = rest & ~d.party.isin(set().union(*SEATED.values()))
    for m in man.itertuples():
        hit = open_ & full.str.contains(m.name_regex) & d.date.between(m.date_from, m.date_to)
        d.loc[hit, "party"] = m.party
        d.loc[hit, "role_source"] = d.loc[hit, "role_source"] + "+manual"
    bad = d[g & ~d.party.isin(set().union(*SEATED.values()) | {"parteilos"})]
    if len(bad):
        print(bad.groupby(["redner_id", "redner_vorname", "redner_nachname", "party"], dropna=False).date.agg(["min", "max", "size"]).to_string())
        sys.exit("STOP: government speakers without a party; add them to gov_party_manual.csv")

    # samples and flags
    d["word_count"] = d.text.str.split().str.len()
    d["chair_cut_words"] = d.orig_word_count - d.word_count
    seated = pd.Series([p in SEATED[w] for p, w in zip(d.party, d.wp)], index=d.index)
    d["speaker_ok"] = (d.role.isin(["mp", "government"]) & seated & (d.fraktionslos == 0)).astype(int)
    d["main_sample"] = (d.speaker_ok.astype(bool) & (d.word_count >= MIN_WORDS)).astype(int)
    d["robust_short_50_99"] = (d.speaker_ok.astype(bool) & d.word_count.between(SHORT_MIN, MIN_WORDS - 1)).astype(int)
    d["zq_request"] = d.kommentare.map(zq_request).astype(int)
    d["zq_opens"] = d.text.map(zq_opens).astype(int)
    d["government"] = [int(p in next(s for a, s in reversed(COALITIONS) if t >= a)) for p, t in zip(d.party, d.date)]
    d["quarter"] = d.date_ts.dt.to_period("Q").astype(str)
    d["event_quarter"] = [(pd.Period(q, freq="Q") - ENTRY_Q).n for q in d.quarter]
    d["entry_quarter"] = (d.event_quarter == 0).astype(int)
    v = pd.read_csv(V610, usecols=["speech_id", "text"], dtype=str)
    d["scored_v6_10"] = d.speech_id.isin(set(v.speech_id)).astype(int)
    same = d.merge(v, on="speech_id", suffixes=("", "_v"))
    print(f"v6.10 input: {len(v):,} speeches, {len(same):,} found here, text identical {(same.text == same.text_v).mean():.4f}")

    cols = ["speech_id", "source", "wp", "sitting", "date", "quarter", "event_quarter", "entry_quarter", "party", "role",
            "role_source", "government", "segment", "to_record", "speaker_ok", "main_sample", "robust_short_50_99",
            "scored_v6_10", "word_count", "orig_word_count", "chair_cut_words", "chair_rule", "zq_request", "zq_opens",
            "redner_id", "redner_vorname", "redner_nachname", "redner_rolle", "kommentare", "text"]
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "checks").mkdir(exist_ok=True)
    d[cols].to_csv(OUT / "speeches.csv.gz", index=False)
    s = d[(d.main_sample + d.robust_short_50_99 > 0) & (d.scored_v6_10 == 0)]
    s[[c for c in cols if c != "kommentare"]].assign(state="Bundestag").to_csv(OUT / "scoring_input.csv", index=False)
    print(f"written: {len(d):,} speeches; scoring input {len(s):,} (main {s.main_sample.sum():,}, short {s.robust_short_50_99.sum():,})")
    return d


if __name__ == "__main__":
    main()

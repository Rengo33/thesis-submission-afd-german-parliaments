"""Build the Bundestag scoring input for the window 2013 to 2019 from CPP-BT, with the same settings as the state parliament corpus.

  python3 prepare_window_2013_2019.py <path to CPP-BT_..._Reden_Gesamt.csv>

Window     22 Oct 2013 (first sitting of the 18th Bundestag) to 31 Dec 2019. The entry quarter 2017Q4 is left out;
           event_quarter is counted from 2017Q4 (AfD's first sitting 24 Oct 2017).
Chair text Trailing chair text (closing the debate, votes, results, roll-call lists, calling the next speaker) is cut
           first, so every length rule applies to the cut text (chair_text.py; orig_word_count, chair_cut_words,
           chair_rule). Interposed questions cannot be split off: flags zq_request and zq_opens.
Length     main_sample = 100+ words (text.split(), as word_count in the Landtag corpus). robust_short_50_99 = all
           speeches of 50-99 words that pass every other rule (the Landtag draws 3,000 of them; the Bundestag has
           about 1,000, so all are taken). Both go into the scoring input.
Speakers   MPs of a parliamentary group, and federal government members: chancellor, federal ministers, Staatsminister
           and parliamentary state secretaries (the Landtag corpus counts state secretaries as government members and
           keeps them with their party, apply_cabinet_roster.py). Left out: the presidium (Präsident, Vizepräsident,
           Alterspräsident), fraktionslos MPs, and everyone else with a role in CPP-BT (Land ministers and premiers in
           Bundesrat debates, Wehrbeauftragter, Beauftragte der Bundesregierung, civil-service state secretaries,
           guests). An MP's group must be seated in that term: this drops the FDP Wehrbeauftragter Hellmut
           Königshaus, whose four WP18 speeches carry group FDP and no role.
Party      MPs: redner_fraktion. Government members: cabinet_parties_2013_2019.csv (Merkel II caretaker, Merkel III,
           Merkel IV; dates from the Bundestag's Datenhandbuch, chapters 6.1-6.3; one row per office period),
           CSU counted as CDU as for MPs. The script stops with an error listing every
           government speaker it cannot map, or whose protocol group contradicts the roster.
Role gaps  CPP-BT codes no speaker role before 4 Jun 2014, and later whole sittings (e.g. question time of 4 Feb 2015)
           also lack it: ministers and state secretaries then appear as plain MPs of their group. A speech without a
           role counts as government when the speaker is in the roster and in office on that day (role_source =
           roster), except on free-vote days (FREE_VOTE_DAYS), where cabinet members speak as MPs; otherwise
           CPP-BT's role is used (role_source = cpp). A bare "Staatsminister"/"Minister" without a
           federal ministry is a Land minister (e.g. Sven Morlok, Sachsen) and is left out.
Periods    period (mutually exclusive): before_nocampaign 2013Q4-2016Q3 | campaign 2016Q4-2017Q3 | after1 2018 |
           after2_y2 2019. Overlapping sets as 0/1 columns: p_before_all (2013Q4-2017Q3), p_before_nocampaign,
           p_campaign, p_after1 (2018), p_after2 (2018-2019).

Writes bt_input_v6_10.csv and prints counts by party x year, period and role, the robustness sample and the flags.
Documentation: README.md of code/corpus.
"""
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chair_text import chair_cut, zq_opens, zq_request  # noqa: E402

import pandas as pd

CSV = sys.argv[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "bt_input_v6_10.csv"
ROSTER = HERE / "cabinet_parties_2013_2019.csv"
COLS = ["rede_id", "wahlperiode", "sitzung_datum", "rede_text", "redner_fraktion", "redner_rolle_kurz",
        "redner_rolle_lang", "redner_vorname", "redner_nachname", "rede_kommentare"]
START, END = "2013-10-22", "2019-12-31"
MIN_WORDS = 100
SHORT_MIN = 50                                   # robust_short_50_99: 50-99 words, all of them
PARTY = {"CDU/CSU": "CDU", "SPD": "SPD", "BÜNDNIS 90/DIE GRÜNEN": "GRUENE", "DIE LINKE": "LINKE",
         "AfD": "AfD", "FDP": "FDP"}
ROSTER_PARTY = {"CDU": "CDU", "CSU": "CDU", "SPD": "SPD", "FDP": "FDP"}
ENTRY_Q = pd.Period("2017Q4", freq="Q")
SEATED = {18: {"CDU", "SPD", "GRUENE", "LINKE"}, 19: {"CDU", "SPD", "GRUENE", "LINKE", "AfD", "FDP"}}
# Free votes (Gruppenanträge, no party line): cabinet members speak here as MPs, so a missing role is not a gap.
FREE_VOTE_DAYS = {"2014-11-13", "2015-07-02", "2015-11-06",   # assisted dying: orientation debate, 1st reading, vote
                  "2017-06-30",                                # same-sex marriage
                  "2018-11-28", "2019-04-11", "2019-06-26"}    # organ donation (orientation, 1st reading), prenatal blood test
MERKEL_III = pd.Timestamp("2013-12-17")          # before: Merkel II (CDU/CSU + FDP, caretaker from 22 Oct 2013)
GOV_ROLE = re.compile(r"^(Bundeskanzler|Bundesminister|Staatsminister|Parl\. Staatssekretär)")
PRESIDIUM = re.compile(r"^(Präsident|Vizepräsident|Alterspräsident)(in)?(\s|$)")


def clean_role(s):
    if not isinstance(s, str):
        return ""
    s = s.replace("\xad", "").replace("B undes", "Bundes").replace("f ür", "für")
    return re.sub(r"\s+", " ", s).strip()


def name_key(first, last):
    """Lower-case name without particles: 'Ursula von' + 'der Leyen' and 'Ursula' + 'Leyen' -> ('ursula', 'leyen')."""
    norm = lambda s: unicodedata.normalize("NFC", s if isinstance(s, str) else "").lower()
    toks = [t for t in (norm(first) + " " + norm(last)).split() if t not in {"von", "der", "de", "van"}]
    f = norm(first).split()
    f = [t for t in f if t not in {"von", "der", "de", "van"}]
    return (f[0] if f else "", toks[-1] if toks else "")


# ---------------------------------------------------------------- read
parts = []
for chunk in pd.read_csv(CSV, usecols=COLS, chunksize=50_000, dtype=str):   # chunked (large file); str avoids dtype guessing
    chunk["date"] = pd.to_datetime(chunk.sitzung_datum, errors="coerce")
    parts.append(chunk[chunk.date.between(START, END)])
d = pd.concat(parts, ignore_index=True)
assert d.date.notna().all(), "unparsed dates"
assert d.rede_id.is_unique, "duplicate rede_id"
d["rede_text"] = d.rede_text.fillna("")
d["orig_word_count"] = d.rede_text.str.split().str.len()
cuts = [chair_cut(t.replace("\xa0", " ")) for t in d.rede_text]     # \xa0 -> space keeps every index unchanged
d["chair_rule"] = [r_ for _, r_ in cuts]
d["rede_text"] = [t if c is None else t[:c].rstrip() for t, (c, _) in zip(d.rede_text, cuts)]
d["word_count"] = d.rede_text.str.split().str.len()
d["chair_cut_words"] = d.orig_word_count - d.word_count
d["role_raw"] = [clean_role(l) or clean_role(k) for l, k in zip(d.redner_rolle_lang, d.redner_rolle_kurz)]
ROLE_START = d.loc[d.role_raw != "", "date"].min()
print(f"read {len(d):,} speeches {d.date.min():%Y-%m-%d} .. {d.date.max():%Y-%m-%d}; "
      f"first sitting with role coding in CPP-BT: {ROLE_START:%Y-%m-%d}")

# ---------------------------------------------------------------- roster
r = pd.read_csv(ROSTER, parse_dates=["from", "to"])
assert set(r.party) <= set(ROSTER_PARTY), f"unknown roster party: {set(r.party) - set(ROSTER_PARTY)}"
r["key"] = [name_key(f, l) for f, l in zip(r.first_name, r.last_name)]
assert (r.groupby("key").party.nunique() == 1).all(), "a person has two parties in the roster"
PARTY_OF = r.groupby("key").party.first().to_dict()                     # one row per office period, same party
SPANS = r.groupby("key")[["from", "to"]].apply(lambda g: list(zip(g["from"], g["to"]))).to_dict()
by_last = r.drop_duplicates("key").groupby(r.key.str[1]).key.apply(list).to_dict()


def roster_key(first, last, fraktion):
    """Roster entry for a speaker; a missing first name matches a unique last name of the same group."""
    k = name_key(first, last)
    if k in PARTY_OF:
        return k
    if k[0] == "":
        cands = [c for c in by_last.get(k[1], [])
                 if not isinstance(fraktion, str) or PARTY.get(fraktion) == ROSTER_PARTY[PARTY_OF[c]]]
        if len(cands) == 1:
            return cands[0]
    return None


def in_office(key, date):
    return key is not None and any(a <= date <= b for a, b in SPANS[key])


def office_mask(df):
    return pd.Series([in_office(k, t) for k, t in zip(df.rkey, df.date)], index=df.index, dtype=bool)


# ---------------------------------------------------------------- roles
d["rkey"] = [roster_key(f, l, fr) for f, l, fr in zip(d.redner_vorname, d.redner_nachname, d.redner_fraktion)]
has_role = d.role_raw != ""
fed_gov = (has_role & d.role_raw.str.match(GOV_ROLE) & ~d.role_raw.str.contains(r"\(")   # "(Sachsen)" = Land minister
           & ~d.role_raw.isin(["Staatsminister", "Staatsministerin"]))                     # bare title = Land minister
presidium = has_role & d.role_raw.str.match(PRESIDIUM)
free_vote = d.sitzung_datum.isin(FREE_VOTE_DAYS)
roster_gov = ~has_role & ~free_vote & office_mask(d)
d["role"] = "other"
d.loc[~has_role, "role"] = "mp"
d.loc[fed_gov | roster_gov, "role"] = "government"
d.loc[presidium, "role"] = "presidium"
d["role_source"] = "cpp"
d.loc[roster_gov, "role_source"] = "roster"

rg = d[roster_gov & (d.word_count >= MIN_WORDS)]
print(f"{len(rg)} speeches (100+ words) without a role in CPP-BT set to government from the roster: "
      f"{(rg.date < ROLE_START).sum()} before {ROLE_START:%Y-%m-%d}, {(rg.date >= ROLE_START).sum()} after; "
      f"{(~has_role & free_vote & office_mask(d) & (d.word_count >= MIN_WORDS)).sum()} on free-vote days stay MP speeches")

# ---------------------------------------------------------------- party
d["party"] = d.redner_fraktion.map(PARTY)
g = d.role == "government"
gk = d.loc[g, "rkey"]
unmapped = d.loc[g & d.rkey.isna(), ["redner_vorname", "redner_nachname", "role_raw"]].drop_duplicates()
if len(unmapped):
    sys.exit("STOP: government speakers not in cabinet_parties_2013_2019.csv:\n" + unmapped.to_string())
roster_party = gk.map(lambda k: ROSTER_PARTY[PARTY_OF[k]])
clash = d.loc[g & d.party.notna() & (d.party != roster_party.reindex(d.index)),
              ["redner_vorname", "redner_nachname", "redner_fraktion"]].drop_duplicates()
if len(clash):
    sys.exit("STOP: protocol group contradicts the roster party:\n" + clash.to_string())
d.loc[g, "party"] = roster_party
gw = d[g & (d.word_count >= MIN_WORDS)]
off = gw[~office_mask(gw)]
if len(off):
    print(f"note: {len(off)} government speeches fall outside the roster's office dates (party still unique per person): "
          f"{off.groupby(['redner_vorname', 'redner_nachname']).date.agg(['min', 'max']).astype(str).to_dict('index')}")

# ---------------------------------------------------------------- sample
print("\nspeeches by role before filters (100+ words after the chair-text cut):",
      d[d.word_count >= MIN_WORDS].role.value_counts().to_dict())
print("left out, role 'other' (100+ words):",
      d[(d.role == "other") & (d.word_count >= MIN_WORDS)].role_raw.value_counts().to_dict())
unseated = (d.role == "mp") & d.party.notna() & (d.word_count >= SHORT_MIN) & \
    ~pd.Series([p in SEATED[int(w)] for p, w in zip(d.party, d.wahlperiode)], index=d.index)
print("left out, MP of a group not seated in that term (50+ words):",
      d[unseated].groupby(["redner_vorname", "redner_nachname", "redner_fraktion"]).size().to_dict())
d = d[d.role.isin(["mp", "government"]) & d.party.notna() & ~unseated & (d.word_count >= SHORT_MIN)].copy()
d["main_sample"] = (d.word_count >= MIN_WORDS).astype(int)
d["robust_short_50_99"] = (d.word_count < MIN_WORDS).astype(int)
d["zq_request"] = d.rede_kommentare.map(zq_request).astype(int)
d["zq_opens"] = d.rede_text.map(zq_opens).astype(int)
assert d.rede_text.str.strip().ne("").all(), "empty speech text"
assert d[d.role == "government"].party.notna().all()

d["quarter"] = d.date.dt.to_period("Q")
d["event_quarter"] = d.quarter.apply(lambda q: (q - ENTRY_Q).n)
d = d[d.event_quarter != 0].copy()                                       # drop the entry quarter 2017Q4
d["phase"] = d.event_quarter.map(lambda e: "before" if e < 0 else "after")
q = d.quarter.astype(str)
d["p_before_all"] = q.between("2013Q4", "2017Q3").astype(int)
d["p_before_nocampaign"] = q.between("2013Q4", "2016Q3").astype(int)
d["p_campaign"] = q.between("2016Q4", "2017Q3").astype(int)
d["p_after1"] = q.between("2018Q1", "2018Q4").astype(int)
d["p_after2"] = q.between("2018Q1", "2019Q4").astype(int)
d["period"] = (d.p_before_nocampaign.map({1: "before_nocampaign"}).fillna(d.p_campaign.map({1: "campaign"}))
               .fillna(d.p_after1.map({1: "after1"})).fillna("after2_y2"))
d["wp"] = d.wahlperiode.astype(int)
assert set(d.wp) == {18, 19}
d["government"] = [int(p in ({"CDU", "FDP"} if t < MERKEL_III else {"CDU", "SPD"})) for p, t in zip(d.party, d.date)]

out = (d.rename(columns={"rede_id": "speech_id", "rede_text": "text", "role_raw": "redner_rolle"})
         .assign(state="Bundestag", date=d.date.dt.strftime("%Y-%m-%d"), quarter=q)
         [["speech_id", "text", "party", "state", "date", "quarter", "event_quarter", "phase", "period",
           "p_before_all", "p_before_nocampaign", "p_campaign", "p_after1", "p_after2", "wp", "role", "role_source",
           "government", "main_sample", "robust_short_50_99", "word_count", "orig_word_count", "chair_cut_words",
           "chair_rule", "zq_request", "zq_opens", "redner_vorname", "redner_nachname", "redner_rolle"]])
out.to_csv(OUT, index=False)

M = out[out.main_sample == 1]; S = out[out.robust_short_50_99 == 1]
print(f"\n{len(out):,} speeches written to {OUT.name}: main sample (100+ words) {len(M):,}, robust_short_50_99 {len(S):,}")
cut = out[out.chair_rule.notna()]
print(f"chair-text cut: {len(cut):,} speeches ({100 * len(cut) / len(out):.1f}%), {cut.chair_cut_words.sum():,} words "
      f"({100 * cut.chair_cut_words.sum() / out.orig_word_count.sum():.1f}% of all words) | rules {cut.chair_rule.value_counts().to_dict()}")
print("main sample, party x year:\n", pd.crosstab(M.party, M.date.str[:4], margins=True).to_string())
print("\nmain sample, period x party:\n", pd.crosstab(M.period, M.party, margins=True).to_string())
print("\nmain sample, role x party:\n", pd.crosstab(M.role, M.party, margins=True).to_string())
print("\nmain sample, role_source (government):", M[M.role == "government"].role_source.value_counts().to_dict())
print("\nrobust_short_50_99, period x party:\n", pd.crosstab(S.period, S.party, margins=True).to_string())
print("\nrobust_short_50_99, role:", S.role.value_counts().to_dict())
fl = out.assign(chair_cut=out.chair_rule.notna().astype(int), sample=out.main_sample.map({1: "main", 0: "short"}))
print("\nflags by sample and period (number of speeches):\n",
      fl.groupby(["sample", "period"])[["chair_cut", "zq_request", "zq_opens"]].sum().to_string())
print("\nflags by period, share of main-sample speeches:\n",
      fl[fl.main_sample == 1].groupby("period")[["chair_cut", "zq_request", "zq_opens"]].mean().round(3).to_string())

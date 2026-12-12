"""Audit of the parsed protocol rows (data/rebuilt/<state>.csv), per state and term.

  python3 audit_rows.py <rebuilt dir> <out prefix> [--from YYYY-MM-DD --to YYYY-MM-DD]

Every check counts a known way the parser can fail silently. Rates are per state and term so that one term that differs from
the others of the same state stands out. Writes <out>_table.csv (one row per state x term) and <out>_examples.txt.

  chair_in_speech   a chair header ("Präsidentin X:", "Zweite Vizepräsidentin X:", "Alterspräsident X:") inside a speech row
  mp_in_speech      an MP header ("Name (PARTY):", "Name, PARTY:", "Name [PARTY]:", "Abg. Name PARTY:") inside a speech row
  gov_in_speech     a government header ("Name, Minister ...:", "Minister Name:", "Name (Minister ...):") inside a speech row
  long_chair        chair rows over 300 words (speech text swallowed by the chair)
  chair_share       share of all words that sit in chair rows
  long_interj       interjection rows over 60 words (an unclosed bracket swallowing text, as in Bremen 20/30)
  bad_name          speaker names that are not names (lower case start, digits, over 6 words, words like Drucksache)
  party_switch      MPs whose party label changes within a term (real switches exist; a jump between terms is suspicious)
  salutation        share of MP turns over 100 words that open with an address to the chair or the house
  words             speech words per sitting (compared within the state)
"""
import argparse, collections, glob, os, re
import pandas as pd

ORD = r"(?:(?:Erste|Zweite|Dritte|Vierte|Fünfte|Sechste)[r]?\s+|\d\.\s+|Stellv\.\s+)?"
NM = r"(?:(?:Dr|Prof)\.\s+)*(?:(?:von|van|vom|de)\s+)?[A-ZÄÖÜ][\w\-]+(?:\s+(?:von\s+|van\s+|der\s+)?[A-ZÄÖÜ][\w\-.]+){0,3}"
PARTY = (r"(?:CDU|CSU|SPD|FDP(?:/DVP)?|AfD|GRÜNE|Grüne|BÜNDNIS 90/DIE GRÜNEN|Bündnis 90/Die Grünen|B 90/GRÜNE|B90/GRÜNE|GRÜNE/B90|BÜNDNISGRÜNE|"
         r"DIE LINKE|Die Linke|LINKE|Linksfraktion|SAAR-LINKE|PIRATEN|SSW|NPD|DVU|BMV|FREIE WÄHLER|Gruppe FREIE WÄHLER|BVB/FREIE WÄHLER|BVB/FW|BSW|"
         r"Bündnis Deutschland|BÜNDNIS DEUTSCHLAND|fraktionslos|parteilos|Freie Demokraten)")
CUT = r"(?:^|[.!?–)\]]\s+)"
RX = {
    "chair_in_speech": re.compile(CUT + ORD + r"(?:Vize|Alters|Landtags)?[Pp]räsident(?:in)?\s+" + NM + r"\s*:\s"),
    "mp_in_speech": re.compile(CUT + r"(?:Abg\.\s+|Abgeordnete[r]?\s+)?" + NM + r"(?:\s*\*\))?(?:\s+\([^)]{2,25}\))?(?:\s*\(" + PARTY + r"\)|,\s+" + PARTY + r"|\s+\[" + PARTY + r"\]|\s+" + PARTY + r")\s*(?:\*\))?\s*:\s+[A-ZÄÖÜ]"),
    "gov_in_speech": re.compile(CUT + r"(?:" + NM + r",\s+(?:\w*[Mm]inister(?:in)?|Ministerpräsident(?:in)?|Staatssekretär(?:in)?|Senator(?:in)?)\b[^:()!?]{0,90}"
                                r"|(?:Staats)?[Mm]inister(?:in)?\s+" + NM + r"|" + NM + r"\s+\((?:\w*[Mm]inister|Ministerpräsident|Staatssekretär)[^)]{0,90}\))\s*:\s+[A-ZÄÖÜ]"),
}
SALUT = re.compile(r"^\W{0,3}(?:(?:Vielen|Herzlichen|Recht herzlichen|Schönen|Besten)?\s*Dank[e]?\b|Sehr\s|Verehrte|Liebe|Meine\s|Herr\s|Frau\s|Werte|Hohes Haus|"
                   r"Geschätzte|Guten|Moin|Danke|Ja[,.!]|Gestatten|Kolleg|Wertes|Hochverehrte|Lieber|Exzellenz)")
BADNAME = re.compile(r"^[a-zäöü]|\d|Drucksache|Antrag|Fraktion|Tagesordnung|Gesetz|Beschluss|Bericht|Ausschuss|Punkt|Uhr\b")


def strip_brackets(t):
    return re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", t)


def audit(f, lo, hi):
    st = os.path.basename(f)[:-4]
    d = pd.read_csv(f, low_memory=False)
    if lo:
        d = d[d.Date.astype(str).between(lo, hi)]
    d["w"] = d.Speech.fillna("").str.split().str.len()
    ch, ij = d.Chair.astype(str) == "True", d.Interjection.astype(str) == "True"
    gv = d.Gov.astype(str) == "True" if "Gov" in d else pd.Series(False, index=d.index)
    rows, ex = [], collections.defaultdict(list)
    for p, g in d.groupby("Period"):
        c, i, gvv = ch[g.index], ij[g.index], gv[g.index]
        sp = g[~c & ~i]; txt = sp.Speech.fillna("").map(strip_brackets)
        r = dict(state=st, Period=p, sittings=g.Session.nunique(), speech_rows=len(sp), words_speech=int(g.w[~c & ~i].sum()),
                 words_chair=int(g.w[c].sum()), words_interj=int(g.w[i].sum()))
        for k, rx in RX.items():
            hits = txt.map(lambda t: rx.search(t))
            r[k] = int(hits.notna().sum())
            for h, t in zip(hits[hits.notna()][:4], txt[hits.notna()][:4]):
                ex[(st, p, k)].append(t[max(0, h.start() - 50):h.end() + 40])
        lc = g[c & (g.w > 300)]; r["long_chair"] = len(lc); ex[(st, p, "long_chair")] += [s[:160] for s in lc.Speech.head(3)]
        li = g[i & (g.w > 60)]; r["long_interj"] = len(li); ex[(st, p, "long_interj")] += [s[:200] for s in li.Speech.head(3)]
        names = g.Name.dropna().astype(str) if "Name" in g else pd.Series([], dtype=str)
        bn = names[names.map(lambda n: bool(BADNAME.search(n)) or len(n.split()) > 6)].unique()
        r["bad_name"] = len(bn); ex[(st, p, "bad_name")] += list(bn[:6])
        mp = g[~c & ~i & ~gvv & g.Name.notna()] if "Name" in g else g.iloc[0:0]
        pp = mp.groupby("Name").Party.nunique(); r["party_switch"] = int((pp > 1).sum())
        ex[(st, p, "party_switch")] += [f"{n}: {sorted(mp[mp.Name == n].Party.unique())}" for n in pp[pp > 1].index[:5]]
        # turns: consecutive speech rows of the same name in a sitting, interrupted only by interjections
        tw, first, prev = collections.Counter(), {}, None
        for idx, (ss, nm, cc, ii, gg, sp_) in enumerate(zip(g.Session, g.Name if "Name" in g else [None] * len(g), c, i, gvv, g.Speech.fillna(""))):
            if ii:
                continue
            key = (ss, nm, cc)
            if cc or key != prev:
                prev = key; tid = idx; first[tid] = (sp_, cc or gg)
            if not cc:
                tw[tid] += len(sp_.split())
        long_turns = [first[t][0] for t, n in tw.items() if n >= 100 and not first[t][1]]
        r["mp_turns_100"] = len(long_turns)
        r["salutation"] = round(sum(bool(SALUT.search(t)) for t in long_turns) / max(1, len(long_turns)), 3)
        ex[(st, p, "no_salutation")] += [t[:120] for t in long_turns if not SALUT.search(t)][:5]
        rows.append(r)
    return rows, ex


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("out"); ap.add_argument("--from", dest="lo"); ap.add_argument("--to", dest="hi")
    a = ap.parse_args(); allrows, allex = [], {}
    for f in sorted(glob.glob(a.dir.rstrip("/") + "/*.csv")):
        if f.endswith("_qa.csv"):
            continue
        rows, ex = audit(f, a.lo, a.hi); allrows += rows; allex.update(ex); print(os.path.basename(f), "done", flush=True)
    t = pd.DataFrame(allrows)
    t["chair_share"] = (t.words_chair / (t.words_speech + t.words_chair + t.words_interj)).round(3)
    for k in ["chair_in_speech", "mp_in_speech", "gov_in_speech", "long_interj"]:
        t[k + "_per_1000rows"] = (1000 * t[k] / t.speech_rows.clip(lower=1)).round(2)
    t["speech_words_per_sitting"] = (t.words_speech / t.sittings).round(0)
    t.to_csv(a.out + "_table.csv", index=False)
    with open(a.out + "_examples.txt", "w") as fh:
        for (st, p, k), xs in sorted(allex.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
            if xs:
                fh.write(f"== {st} {p} {k}\n" + "".join(f"   {x!r}\n" for x in xs[:6]))
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
    print(t[["state", "Period", "sittings", "chair_in_speech", "mp_in_speech", "gov_in_speech", "long_chair", "chair_share", "long_interj", "bad_name",
             "party_switch", "salutation", "speech_words_per_sitting"]].to_string(index=False))

"""Sitting date of every PDF, read from its first page; checked against the dates StateParl and ParlDok give.
   python3 -u dates.py   ->  dates.csv (state, term, session, date_index, date_pdf, source)"""
import os, re, subprocess, sys
import pandas as pd
import lt
MON = dict(zip("Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(), range(1, 13)))
M = "|".join(MON)
# "19. Februar 2021", "06./07. Oktober 2020" (first day), "26./28.09.2024", "14.10.2021", "06.10.20"
LONG = re.compile(r"(\d{1,2})\s*\.\s*(?:/\s*\d{1,2}\s*\.\s*|(?:und|bis|-)\s*\d{1,2}\s*\.\s*)?(" + M + r")\s+(20[12]\d)")
NUM = re.compile(r"\b(\d{1,2})\.\s?(?:/\s?\d{1,2}\.\s?)?(\d{1,2})\.\s?(20[12]\d|[12]\d)\b")
def dates_in(t):
    c = [(m.start(), f"{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}") for m in LONG.finditer(t)]
    c += [(m.start(), f"{('20' + m.group(3))[-4:]}-{int(m.group(2)):02d}-{int(m.group(1)):02d}") for m in NUM.finditer(t) if 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(1)) <= 31]
    return [d for _, d in sorted(c)]
def cover(p):
    """All dates on the cover (first 45 lines, publication date removed) and the one the cover gives for the sitting:
    the date on the line with "Sitzung" or ", den", else the first date written with the month name, else the first date."""
    t = subprocess.run(["pdftotext", "-l", "1", "-layout", p, "-"], capture_output=True, text=True).stdout
    L = [re.sub(r"\(?Ausgegeben am[^)\n]*\)?", " ", l) for l in t.split("\n") if l.strip()][:45]
    allc = dates_in("\n".join(L))
    for l in L:
        if re.search(r"Sitzung|, den |tag, ", l) and dates_in(l): return dates_in(l)[0], allc
    longs = [f"{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}" for m in LONG.finditer("\n".join(L))]
    return (longs[0] if longs else allc[0] if allc else ""), allc
def first_date(p): return cover(p)
ix = lt.load_index(); out = []
for r in ix.itertuples():
    p = f"{lt.ROOT}raw/{r.state}/{r.term}/{r.session}.pdf"
    if not os.path.exists(p): continue
    dp, allc = cover(p); di = r.date if r.source in ("stateparl", "parldok") else ""
    # final date: the list date if the cover shows it too; else the cover's sitting date; else the list date
    final, basis = (di, "list_and_cover") if di and di in allc else (dp, "cover") if dp else (di, "list_only")
    out.append(dict(state=r.state, term=r.term, session=r.session, source=r.source, date_index=di, date_pdf=dp, date=final, basis=basis, conflict=bool(di and dp and di not in allc)))
d = pd.DataFrame(out).sort_values(["state", "term", "session"]); d.to_csv(lt.ROOT + "dates.csv", index=False)
print(pd.crosstab(d.state, d.basis).to_string()); print("no date at all:", d[d.date == ""][["state", "term", "session"]].values.tolist())
c = d[d.conflict]; print("list date not on the cover:", len(c)); print(c.groupby("state").size().to_dict())
print(c.groupby("state").head(4)[["state", "term", "session", "date_index", "date_pdf"]].to_string(index=False))
# order check: within a term the dates must not run backwards
d["dt"] = pd.to_datetime(d.date, errors="coerce"); back = d[d.groupby(["state", "term"]).dt.diff().dt.days < 0]
print("dates running backwards:", len(back)); print(back[["state", "term", "session", "date", "basis"]].head(40).to_string(index=False))
print(d.groupby("state").dt.agg(["min", "max"]).to_string())

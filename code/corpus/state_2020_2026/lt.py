"""Landtag protocols April 2020 to today: sitting index, download, parser check. Needs a German IP address (some
parliament sites block other addresses). Run with EXT_DIR set to the working folder.

  python3 -u lt.py index [states]   # index/<state>.csv: sittings from StateParl (to Dec 2023) plus numbers found by trying the next ones
  python3 -u lt.py fetch [states]   # raw/<state>/<term>/<session>.pdf for every row of the index
  python3 -u lt.py check [states]   # check/<state>.csv: what rebuild_protocols.py makes of every PDF

URLs come from rebuild_protocols.py; sittings after StateParl's last one are found by counting upwards until MISS numbers in a
row give no PDF, then the next term from sitting 1. States whose file name holds the date (BW, BY, SH) are searched day by day.
"""
import csv, datetime as dt, os, re, subprocess, sys, time
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")); os.environ.setdefault("SPEAKGER_DIR", "/tmp")
import rebuild_protocols as rp

ROOT = os.environ["EXT_DIR"].rstrip("/") + "/"; MISS = 6; TODAY = dt.date.today()
AB = {"bb": "Brandenburg", "be": "Berlin", "bw": "Baden-Württemberg", "by": "Bayern", "hb": "Bremen", "he": "Hessen", "hh": "Hamburg",
      "mv": "Mecklenburg-Vorpommern", "ni": "Niedersachsen", "nw": "Nordrhein-Westfalen", "rp": "Rheinland-Pfalz", "sh": "Schleswig-Holstein",
      "sl": "Saarland", "sn": "Sachsen", "st": "Sachsen-Anhalt", "th": "Thüringen"}
UA = "Mozilla/5.0 (research; plenary protocols)"

def curl(url, out=None, head=False, t=90):
    """True if the address gives a PDF. head: first bytes only."""
    if head:
        r = subprocess.run(["curl", "-s", "-L", "--max-time", "25", "-A", UA, "-r", "0-7", url], capture_output=True)
        return r.stdout[:4] == b"%PDF"
    tmp = out + ".part"
    subprocess.run(["curl", "-s", "-L", "--max-time", str(t), "--retry", "2", "--retry-delay", "10", "-A", UA, "-o", tmp, url], capture_output=True)
    ok = os.path.exists(tmp) and open(tmp, "rb").read(4) == b"%PDF"
    if ok: os.replace(tmp, out)
    elif os.path.exists(tmp): os.remove(tmp)
    return ok

def url_of(state, term, s, d=None):
    c = rp.config(state, term)
    if "url" not in c: return None
    if "{d" in c["url"] and d is None: return None
    return c["url"].format(s=s, t=term, d=pd.Timestamp(d) if d is not None else None, r=s % 10)

def sachsen(term, s):
    page = subprocess.run(["curl", "-s", "-L", "--max-time", "40", "-A", UA, rp.STATES["Sachsen"]["warm"].format(s=s, t=term)], capture_output=True).stdout.decode("latin-1", "replace")
    m = re.search(r"https://ws\.landtag\.sachsen\.de/images/[^'&\"]+\.pdf", page); return m.group(0) if m else None

def find_dated(state, term, s, after):
    """BW, BY: the file name holds the day. SH: the month. Try forward from the last known date."""
    last = pd.Timestamp(after).date()
    for k in range(0, 130):
        d = last + dt.timedelta(days=k)
        if d > TODAY: return None
        if state == "Schleswig-Holstein" and k and d.day != 1: continue
        if state != "Schleswig-Holstein" and d.weekday() > 4: continue
        u = url_of(state, term, s, d)
        if curl(u, head=True): return d, u
        time.sleep(0.15)
    return None

def index():
    P = pd.read_csv(os.path.join(os.environ["STATEPARL_DIR"], "protocols.csv")); P = P[P.date >= "2020-04-01"]
    want = sys.argv[2:] or sorted(AB.values())               # python3 lt.py index [states]: other states keep their rows
    rows = [dict(state=AB[r.state], term=int(r.period), session=int(r.nth), date=r.date, url="", source="stateparl", stateparl_url=r.url) for r in P.itertuples() if AB[r.state] in want]
    done = {(r["state"], r["term"], r["session"]) for r in rows}
    for state in want:
        c = rp.STATES[state]
        if "index" in c:                                     # ParlDok: every protocol of the listed terms
            ix = pd.read_csv(ROOT + "spec/" + c["index"], dtype={"number": str})
            for r in ix.itertuples():
                num = re.sub(r"\D", "", str(r.number))
                if not num: continue
                d = pd.to_datetime(r.date, format="%d.%m.%Y", errors="coerce")
                if pd.isna(d) or d < pd.Timestamp("2020-04-01"): continue
                key = (state, int(r.term), int(num))
                hit = next((x for x in rows if (x["state"], x["term"], x["session"]) == key), None)
                if hit: hit["url"] = r.url
                else: rows.append(dict(state=state, term=int(r.term), session=int(num), date=str(d.date()), url=r.url, source="parldok", stateparl_url="")); done.add(key)
            pd.DataFrame([r for r in rows if r["state"] == state]).to_csv(ROOT + "index/" + state + ".csv", index=False)
            print(state, "from ParlDok index", sum(r["state"] == state for r in rows), flush=True); continue
        mine = [r for r in rows if r["state"] == state]; last = max(mine, key=lambda r: (r["date"], r["session"]))
        term, s, after, new = last["term"], last["session"], last["date"], 0
        for t in (term, term + 1, term + 2):
            miss, s = 0, (s if t == term else 0)
            while miss < MISS:
                s += 1
                if (state, t, s) in done: continue
                if "{d" in c["url"]:
                    hit = find_dated(state, t, s, after)
                    if hit: after = str(hit[0] + dt.timedelta(days=0 if state == "Schleswig-Holstein" else 1)); u, d = hit[1], str(hit[0])
                    else: u, d = None, ""
                else:
                    u = sachsen(t, s) if state == "Sachsen" else url_of(state, t, s); d = ""
                    if u and not curl(u, head=True): u = None
                    time.sleep(0.3)
                if u: rows.append(dict(state=state, term=t, session=s, date=d, url=u, source="counted", stateparl_url="")); new += 1; miss = 0
                else: miss += 1
            if t > term and not any(r["state"] == state and r["term"] == t for r in rows): break
        print(f"{state}: {len(mine)} from StateParl, {new} more found by counting (last {max((r['term'], r['session']) for r in rows if r['state'] == state)})", flush=True)
        pd.DataFrame([r for r in rows if r["state"] == state]).to_csv(ROOT + "index/" + state + ".csv", index=False)

def load_index():
    """index/<state>.csv, plus the states that are only in the single file index.csv."""
    import glob
    parts = [pd.read_csv(f) for f in sorted(glob.glob(ROOT + "index/*.csv"))]; have = {p.state.iloc[0] for p in parts if len(p)}
    if os.path.exists(ROOT + "index.csv"): old = pd.read_csv(ROOT + "index.csv"); parts.append(old[~old.state.isin(have)])
    return pd.concat(parts, ignore_index=True).fillna("")

def fetch():
    ix = load_index(); log = []
    if len(sys.argv) > 2: ix = ix[ix.state.isin(sys.argv[2:])]
    for i, r in enumerate(ix.itertuples()):
        out = f"{ROOT}raw/{r.state}/{r.term}/{r.session}.pdf"; os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out): continue
        cands = [r.url] if r.url else []
        if not cands:
            if r.state == "Sachsen": cands.append(sachsen(r.term, r.session))
            elif "index" not in rp.STATES[r.state]: cands.append(url_of(r.state, r.term, r.session, r.date or None))
        if r.stateparl_url and r.stateparl_url.lower().split("?")[0].endswith((".pdf", ".xhtml")) or "datei_id" in r.stateparl_url or "FileName" in r.stateparl_url: cands.append(r.stateparl_url)
        ok = False
        for u in [u for u in cands if u]:
            ok = curl(u, out)
            if ok: break
        if not ok: log.append((r.state, r.term, r.session, r.date)); print("MISSING", r.state, r.term, r.session, r.date, flush=True)
        time.sleep(rp.STATES[r.state].get("delay", 0.6))
        if i % 100 == 0: print(f"{i}/{len(ix)}", flush=True)
    pd.DataFrame(log, columns=["state", "term", "session", "date"]).to_csv(ROOT + "missing.csv", index=False); print("fetch done, missing", len(log), flush=True)

HEADER = re.compile(r"^(?:Abg\.|Abgeordnete[r]?)?\s*(?:[A-ZÄÖÜ][\w\-.]+\s+){1,5}[\(\[]([^)\]]{2,45})[\)\]]\s*(?:\*\))?\s*:")
COMMA = re.compile(r"^(?:Abg\.|Abgeordnete[r]?)?\s*(?:[A-ZÄÖÜ][\w\-.]+\s+){0,4}[A-ZÄÖÜ][\w\-.]+,\s+([A-ZÄÖÜ][^:,]{1,45}):")
DATE = re.compile(r"(\d{1,2})\.\s*(Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\s+(20\d\d)")
MON = dict(zip("Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(), range(1, 13)))

def check():
    for state in sys.argv[2:] or sorted(AB.values()): check_state(state)

def check_state(state):
    ix = load_index(); ix = ix[ix.state == state]; out = []; os.makedirs(ROOT + "check", exist_ok=True)
    for r in ix.itertuples():
        p = f"{ROOT}raw/{r.state}/{r.term}/{r.session}.pdf"
        if not os.path.exists(p): continue
        try:
            lines = rp.text(p, rp.STATES[r.state]["top"]); rows = rp.parse(lines, r.state, r.term)
        except Exception as e:
            out.append(dict(state=r.state, term=r.term, session=r.session, date=r.date, error=f"{type(e).__name__}: {str(e)[:80]}")); continue
        d = pd.DataFrame(rows) if rows else pd.DataFrame(columns=["Chair", "Party", "Name", "Interjection", "Gov", "Speech"])
        w = d.Speech.fillna("").str.split().str.len(); sp = d[(d.Chair == False) & (d.Interjection == False)]; ws = w[sp.index]
        c = rp.config(r.state, r.term); known = set(c["party"]); unknown = {}
        for l in lines:                                      # lines that look like a speaker line with a party the config does not know
            for rx in (HEADER, COMMA):
                m = rx.match(l)
                if m and m.group(1).strip() not in known and not re.search(c["gov"] + "|" + c.get("chair", rp.CHAIR), l) and len(l) < 120:
                    unknown[m.group(1).strip()] = unknown.get(m.group(1).strip(), 0) + 1
        date = r.date
        if not date or r.source == "counted":              # counted sittings: the date in the index is a guess (BW) or empty
            date = ""
            m = DATE.search(" ".join(lines[:60])) or DATE.search(subprocess.run(["pdftotext", "-l", "1", p, "-"], capture_output=True, text=True).stdout)
            if m: date = f"{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}"
        byp = ws.groupby(sp.Party).sum().to_dict()
        out.append(dict(state=r.state, term=r.term, session=r.session, date=date, source=r.source, raw_words=sum(len(l.split()) for l in lines), parsed_words=int(w.sum()),
                        speech_words=int(ws.sum()), speakers=sp.Name.nunique(), chair_rows=int((d.Chair == True).sum()), interjections=int((d.Interjection == True).sum()),
                        longest_turn=int(ws.max()) if len(ws) else 0, parties=";".join(f"{k}:{v}" for k, v in sorted(byp.items(), key=lambda x: -x[1])),
                        unknown=";".join(f"{k}:{v}" for k, v in sorted(unknown.items(), key=lambda x: -x[1])[:12]), error=""))
        if len(out) % 50 == 0: print(state, len(out), flush=True)
    pd.DataFrame(out).to_csv(ROOT + "check/" + state + ".csv", index=False); print("check done", state, len(out), flush=True)

if __name__ == "__main__":
    {"index": index, "fetch": fetch, "check": check}[sys.argv[1]]()

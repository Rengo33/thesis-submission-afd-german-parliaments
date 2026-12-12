"""Sitting numbers missing inside the terms, before the first sitting of a new term, and after the last sitting of a
finished term: try the Landtag address, download what exists, add it to the index (source "counted_gap").
   python3 -u gaps.py"""
import os, sys, time
import pandas as pd
import lt
rp = lt.rp; ix = lt.load_index(); new = []
ix["have"] = [os.path.exists(f"{lt.ROOT}raw/{s}/{t}/{n}.pdf") for s, t, n in zip(ix.state, ix.term, ix.session)]
for state, g in ix.groupby("state"):
    if "index" in rp.STATES[state] or state == "Schleswig-Holstein": continue            # ParlDok lists are complete; SH comes from sh_mirror.py
    terms = sorted(g.term.unique())
    for t in terms:
        h = set(g[(g.term == t) & g.have].session); lo, hi = min(h), max(h)
        cand = [n for n in range(lo, hi + 1) if n not in h]
        if t != terms[0]: cand += list(range(1, lo))                                       # a term that starts inside the window
        if t != terms[-1]: cand += list(range(hi + 1, hi + 9))                             # a term that ends inside the window
        found = []
        for n in cand:
            out = f"{lt.ROOT}raw/{state}/{t}/{n}.pdf"; os.makedirs(os.path.dirname(out), exist_ok=True)
            u = lt.sachsen(t, n) if state == "Sachsen" else lt.url_of(state, t, n, "2021-01-01")   # BW ignores the date; BY, see below
            if state == "Bayern": u = None                                                 # Bayern needs the real date: listed, not tried
            if u and lt.curl(u, out): found.append(n); new.append(dict(state=state, term=t, session=n, date="", url=u, source="counted_gap", stateparl_url=""))
            time.sleep(0.4)
        print(state, t, "tried", cand, "found", found, flush=True)
if new:
    for state, rows in pd.DataFrame(new).groupby("state"):
        f = lt.ROOT + "index/" + state + ".csv"
        old = pd.read_csv(f) if os.path.exists(f) else ix[ix.state == state].drop(columns="have")
        pd.concat([old, rows], ignore_index=True).drop_duplicates(["state", "term", "session"], keep="first").to_csv(f, index=False)
print("added", len(new))

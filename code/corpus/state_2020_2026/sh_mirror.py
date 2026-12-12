"""Schleswig-Holstein, April 2020 to December 2023: the protocols of index/Schleswig-Holstein.csv from the StateParl mirror
(assets.stateparl.de) to raw/Schleswig-Holstein/<term>/<session>.pdf. Run in EXT_DIR."""
import os, time, pandas as pd, lt
d = pd.read_csv("index/Schleswig-Holstein.csv"); ok = 0
for r in d.itertuples():
    out = f"raw/Schleswig-Holstein/{r.term}/{r.session}.pdf"; os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out) or lt.curl(f"https://assets.stateparl.de/protocols/sh_{r.term}_{r.session}.pdf", out): ok += 1
    else: print("MISSING", r.term, r.session, flush=True)
    time.sleep(0.5)
print("done", ok, "of", len(d), flush=True)

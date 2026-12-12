"""State parliaments, April 2020 to November 2026: parse every downloaded protocol into SpeakGer-format rows with
rebuild_protocols.py (no SpeakGer comparison) and write data/rebuilt/<state>.csv. Runs in code/corpus/src; EXT_DIR is the
working folder of this build (dates.csv, the PDFs, a SpeakGer stub).

   python3 -u ext_rebuild.py dates      # dates.csv -> spec/session_dates_official.csv (sittings from April 2020 only)
   python3 -u ext_rebuild.py build [states]
"""
import os, sys
from multiprocessing import Pool
from pathlib import Path
import pandas as pd
ROOT = Path(os.environ["EXT_DIR"]); os.environ["SPEAKGER_DIR"] = str(ROOT / "speakger_stub")
import rebuild_protocols as rp
FIX = {("Sachsen", 8, 36): "2026-11-05"}        # cover says "5. November 2024" (typo; 8/35 is 4 Nov 2026)

def dates():
    d = pd.read_csv(ROOT / "dates.csv").fillna("")
    for (s, t, n), v in FIX.items(): d.loc[(d.state == s) & (d.term == t) & (d.session == n), "date"] = v
    d = d[d.date != ""]
    out = d[["state", "term", "session", "date"]].assign(url="", source="extension_" + d.basis)
    out.to_csv(rp.SPEC / "session_dates_official.csv", index=False); print(len(out), "dates written")

def one(state):
    d = pd.read_csv(rp.SPEC / "session_dates_official.csv"); d = d[d.state == state]; parts = []
    for t, g in d.groupby("term"):
        ss = [int(s) for s in sorted(g.session) if (rp.PIPELINE / "data" / "raw_protocols" / state / str(t) / f"{s}.pdf").exists()]
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()) as log: parts.append(rp.build(state, int(t), ss, ROOT / "speakger_stub"))
        bad = [l for l in log.getvalue().split("\n") if "no protocol" in l or "nothing parsed" in l]
        print(state, t, len(ss), "sittings", len(parts[-1]), "rows", ("| " + "; ".join(bad)) if bad else "", flush=True)
    out = pd.concat(parts, ignore_index=True); (rp.PIPELINE / "data" / "rebuilt").mkdir(parents=True, exist_ok=True)
    out.sort_values(["Period", "Session"], kind="stable").to_csv(rp.PIPELINE / "data" / "rebuilt" / f"{state}.csv", index=False)
    return state, len(out)

if __name__ == "__main__":
    if sys.argv[1] == "dates": dates()
    else:
        states = sys.argv[2:] or sorted(rp.STATES)
        with Pool(4) as pool:
            for s, n in pool.imap_unordered(one, states): print("done", s, n, flush=True)

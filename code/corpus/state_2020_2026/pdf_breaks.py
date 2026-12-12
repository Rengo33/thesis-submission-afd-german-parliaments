"""For each flagged speech: the place in the protocol PDF where StateParl says another speaker begins, with the lines before it.
   python3 pdf_breaks.py <sp_sample.csv> <flags.csv> <sp_runs.txt>"""
import os, re, sys
import pandas as pd
os.environ["SPEAKGER_DIR"] = os.path.join(os.environ["EXT_DIR"], "speakger_stub"); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import rebuild_protocols as rp
S = pd.read_csv(sys.argv[1]).set_index("speech_id"); F = pd.read_csv(sys.argv[2])
norm = lambda t: re.findall(r"[a-zäöüß0-9]+", str(t).lower())
runs, cur = {}, None
for l in open(sys.argv[3]):
    m = re.match(r"=== (\S+)", l)
    if m: cur = m.group(1); runs[cur] = []; continue
    m = re.match(r"\s+(\d+)-\s*(\d+) (.*?): (.*)", l)
    if m and cur: runs[cur].append((int(m.group(1)), m.group(3)))
for f in F.itertuples():
    x = S.loc[f.speech_id]; w = norm(x.text); rr = runs.get(f.speech_id, [])
    print(f"\n######## {f.speech_id} {x.state} {x.Period}/{x.Session} {x.date} ours: {x.speaker_name} ({x.party}), {x.word_count} words | flags: " + ",".join(k for k in ("party_diff", "mixed", "short") if getattr(f, k)))
    p = os.environ["EXT_DIR"] + f"/raw/{x.state}/{x.Period}/{x.Session}.pdf"
    L = rp.text(p, rp.STATES[x.state]["top"]); N = [" ".join(norm(l)) for l in L]
    points = [a for a, who in rr[1:]] if len(rr) > 1 else [0]
    for a in points[:3]:
        key = " ".join(w[a:a + 4]); hit = next((i for i, n in enumerate(N) if key and key in n), None)
        if hit is None:
            key = " ".join(w[a:a + 2]); hit = next((i for i, n in enumerate(N) if key and key in n), None)
        print(f"  -- break at word {a} ('{' '.join(w[a:a + 6])}'), PDF line {hit}")
        if hit is not None:
            for l in L[max(0, hit - 5):hit + 2]: print("     |", l[:120])

"""For given speech ids: walk our text and print runs of the StateParl speaker who owns each 6-word sequence.
   python3 sp_runs.py <sample.csv> <StateParl paragraphs.csv.gz> <speech_id ...>   (run in checks/, it reads sp_match.py)"""
import sys, pandas as pd
exec(open('sp_match.py').read().split('s = pd.read_csv')[0])          # CODE, norm
ids = sys.argv[3:]
s = pd.read_csv(sys.argv[1]); s = s[s.speech_id.isin(ids)]
need = {f"{CODE[r.state]}_{r.Period}_{r.Session}" for r in s.itertuples()}
p = pd.concat(c[c.protocol.isin(need)] for c in pd.read_csv(sys.argv[2], dtype=str, chunksize=500000))
p['seq'] = p.sequence_number.astype(int)
sh = lambda w: [' '.join(w[i:i + 6]) for i in range(len(w) - 5)]
for r in s.itertuples():
    g = p[p.protocol == f"{CODE[r.state]}_{r.Period}_{r.Session}"].sort_values('seq').reset_index(drop=True)
    owner, seen = {}, set()
    for i, t in enumerate(g.content.map(norm)):
        for x in set(sh(t.split())):
            if x in seen: owner.pop(x, None)
            else: owner[x] = i; seen.add(x)
    w = norm(r.text).split(); runs = []
    for i, x in enumerate(sh(w)):
        if x not in owner: continue
        k = owner[x]; who = f"{g.loc[k,'speaker_name']} [{g.loc[k,'affiliation']}]"
        if runs and runs[-1][0] == who: runs[-1][2] = i
        else: runs.append([who, i, i])
    print(f"=== {r.speech_id} {r.state} {r.date} ours: {r.speaker_name} ({r.party}) {len(w)} words")
    for who, a, b in runs:
        if b - a >= 3: print(f"   {a:5d}-{b:5d} {who}: {' '.join(w[a:a+14])} ...")

"""Check a sample of analysis_ok speeches against StateParl 2.0 (independent source).

  python3 sp_match.py <sample.csv from final_check.py> <StateParl paragraphs.csv.gz> <out.csv>

For each speech: find the StateParl paragraph holding its opening words and the one holding its
closing words (same sitting). Report StateParl's speaker/affiliation for both, and whether any other
non-chair speaker talks in between (a sign we glued two speakers together).
"""
import re, sys, pandas as pd
CODE = {'Brandenburg': 'bb', 'Berlin': 'be', 'Baden-Württemberg': 'bw', 'Bayern': 'by', 'Bremen': 'hb', 'Hessen': 'he',
        'Hamburg': 'hh', 'Mecklenburg-Vorpommern': 'mv', 'Niedersachsen': 'ni', 'Nordrhein-Westfalen': 'nw',
        'Rheinland-Pfalz': 'rp', 'Schleswig-Holstein': 'sh', 'Saarland': 'sl', 'Sachsen': 'sn', 'Sachsen-Anhalt': 'st',
        'Thüringen': 'th'}
norm = lambda t: ' '.join(re.findall(r'[a-zäöüß0-9]+', str(t).lower()))

def find(paras, text, from_end=False):
    """Paragraph holding a 7-word sequence of the text that occurs in exactly one paragraph of the sitting."""
    w = norm(text).split()
    cands = [' '.join(w[i:i + 7]) for i in range(0, max(1, len(w) - 7), 2)]
    if from_end: cands = cands[::-1]
    for c in cands:
        hit = paras.index[paras.norm.str.contains(c, regex=False)]
        if len(hit) == 1: return hit[0]
    return None

s = pd.read_csv(sys.argv[1])
need = {f"{CODE[r.state]}_{r.Period}_{r.Session}" for r in s.itertuples()}
p = pd.concat(c[c.protocol.isin(need)] for c in pd.read_csv(sys.argv[2], dtype=str, chunksize=500000))
p['seq'] = p.sequence_number.astype(int)
by = {k: g.sort_values('seq') for k, g in p.groupby('protocol')}
print(len(p), 'paragraphs in', len(by), 'of', len(need), 'sittings', flush=True)
rows = []
sh = lambda w: [' '.join(w[i:i + 6]) for i in range(len(w) - 5)]
for r in s.itertuples():
    g = by.get(f"{CODE[r.state]}_{r.Period}_{r.Session}")
    if g is None:
        rows.append(dict(speech_id=r.speech_id, status='no_sitting')); continue
    g = g.reset_index(drop=True)
    owner, seen = {}, set()                       # 6-word sequence -> paragraph, only if unique in the sitting
    for i, t in enumerate(g.content.map(norm)):
        for x in set(sh(t.split())):
            if x in seen: owner.pop(x, None)
            else: owner[x] = i; seen.add(x)
    ours = sh(norm(r.text).split())
    hits = [owner[x] for x in ours if x in owner]
    if len(hits) < 0.3 * len(ours):
        rows.append(dict(speech_id=r.speech_id, status='no_text_match', found=round(len(hits) / max(1, len(ours)), 3))); continue
    h = g.loc[hits]
    spk = h.speaker_id.fillna(h.affiliation)
    me = spk.value_counts().index[0]
    mine = h[spk == me]
    other = h[(spk != me) & ~h.affiliation.isin(['pre', 'ijn'])]
    # recall: the speaker's paragraphs between first and last matched paragraph of theirs
    lo, hi = mine.index.min(), mine.index.max()
    blk = g.loc[lo:hi]; blk = blk[blk.speaker_id.fillna(blk.affiliation) == me]
    theirs = set(x for t in blk.content.map(norm) for x in sh(t.split()))
    rows.append(dict(speech_id=r.speech_id, status='matched', found=round(len(hits) / len(ours), 3),
                     sp_name=mine.speaker_name.iloc[0], sp_aff=mine.affiliation.iloc[0],
                     share_main=round(len(mine) / len(hits), 3), share_other_speaker=round(len(other) / len(hits), 3),
                     share_chair=round(h.affiliation.eq('pre').sum() / len(hits), 3),
                     other_names='|'.join(other.speaker_name.fillna('?').unique()[:3]),
                     recall=round(len(theirs & set(ours)) / max(1, len(theirs)), 3), sp_words=sum(len(t.split()) for t in blk.content)))
out = s.drop(columns='text').merge(pd.DataFrame(rows), on='speech_id')
out.to_csv(sys.argv[3], index=False)
print(out.status.value_counts().to_dict())

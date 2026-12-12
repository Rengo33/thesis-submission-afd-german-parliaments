"""Overall check of a clean-corpus build against StateParl 2.0 and internal rules.

  python3 final_check.py <corpus_dir> <stateparl_protocols.csv> <stateparl_party_words.csv> <sample_out.csv> [from to]

from/to (default 2009-01-01 2020-03-31): the dates StateParl is compared on. The corpus from April 2020 passes
2020-04-01 2023-12-31, because StateParl ends in December 2023; its later sittings are left out of sections 1, 2 and 5.

1. Coverage: StateParl sittings 2009-01..2020-03 missing from the build.
2. Party word shares per state x term x party against StateParl.
3. Internal: unique ids among analysis_ok, dates and windows, duplicates, flag rates before/after entry.
4. Interjections linked to a turn, per state.
5. Writes a stratified sample (60 analysis_ok speeches per state) for sp_match.py.
"""
import sys
import pandas as pd

CODE = {'Brandenburg': 'bb', 'Berlin': 'be', 'Baden-Württemberg': 'bw', 'Bayern': 'by', 'Bremen': 'hb', 'Hessen': 'he',
        'Hamburg': 'hh', 'Mecklenburg-Vorpommern': 'mv', 'Niedersachsen': 'ni', 'Nordrhein-Westfalen': 'nw',
        'Rheinland-Pfalz': 'rp', 'Schleswig-Holstein': 'sh', 'Saarland': 'sl', 'Sachsen': 'sn', 'Sachsen-Anhalt': 'st',
        'Thüringen': 'th'}
SPM = {'cdu': 'CDU', 'csu': 'CDU', 'spd': 'SPD', 'grn': 'GRUENE', 'lin': 'LINKE', 'fdp': 'FDP', 'afd': 'AfD', 'gov': 'gov', 'frw': 'FW'}
corpus, prot, pw, out = sys.argv[1:5]
LO, HI = (sys.argv[5], sys.argv[6]) if len(sys.argv) > 6 else ('2009-01-01', '2020-03-31')
d = pd.read_csv(f'{corpus}/speeches.csv.gz', low_memory=False)
d['term'] = d.Period - (d.state == 'Bayern')          # StateParl numbers Bavaria's terms officially

print('== 1 coverage')
ours = {(CODE[s], t, n) for s, t, n in zip(d.state, d.term, d.Session)}
p = pd.read_csv(prot); p = p[p.date.between(LO, HI)]
miss = sorted({(a, b, c) for a, b, c in zip(p.state, p.period, p.nth)} - ours)
print(len(miss), 'StateParl sittings not in the build:', miss)

print('== 2 party shares (speech, split and question turns; government separate)')
t = d[d.kind.isin(['speech', 'split', 'question']) & d.date.between(LO, HI)].copy()
t['p'] = t.party.where(~t.government, 'gov'); t.loc[~t.p.isin(list(SPM.values())), 'p'] = 'other'
sp = pd.read_csv(pw); sp['p'] = sp.affiliation.map(SPM).fillna('other')
rows = []
for st, c in CODE.items():
    o = t[t.state == st].groupby(['term', 'p']).word_count.sum(); s = sp[sp.state == c].groupby(['period', 'p']).w.sum()
    for term in sorted(set(o.index.get_level_values(0)) & set(s.index.get_level_values(0))):
        a, b = o.loc[term] / o.loc[term].sum(), s.loc[term] / s.loc[term].sum()
        rows += [dict(state=st, term=term, party=q, ours=a.get(q, 0), sp=b.get(q, 0)) for q in ['CDU', 'SPD', 'GRUENE', 'LINKE', 'FDP', 'AfD', 'FW']]
r = pd.DataFrame(rows); r = r[(r.ours > 0) | (r.sp > 0)]; r['gap'] = (r.ours - r.sp).abs()
print(f'{len(r)} cells; gap median {r.gap.median():.2%}, 95th {r.gap.quantile(.95):.2%}, max {r.gap.max():.2%}')
flag = r[((r.sp >= .03) & (r.ours < .6 * r.sp)) | ((r.ours >= .03) & (r.sp < .6 * r.ours))]
print('missing-party flags:', flag.round(3).to_dict('records'))

print('== 3 internal')
ok = d[d.analysis_ok]
MW = 300 if ok.word_count.min() >= 300 else 100   # minimum length: 300 if every analysis_ok turn has 300 words or more, else 100
print('turns', len(d), 'analysis_ok', len(ok), ok.window.value_counts().to_dict(), 'parties', ok.party.value_counts().to_dict())
print('ok ids unique', ok.speech_id.is_unique, '| ok duplicate texts', int(ok.text.duplicated().sum()),
      f'| ok < {MW} words', int((ok.word_count < MW).sum()), '| bad dates', int(pd.to_datetime(d.date, errors='coerce').isna().sum()),
      '| window mismatches', int(((ok.date < '2013-07-01') != (ok.window == 'benchmark')).sum()))
base = d[d.kind.isin(['speech', 'split']) & d.word_count.ge(MW) & ~d.toc & d.event_quarter.between(-8, 8) & d.event_quarter.ne(0)]
base = base.assign(post=base.event_quarter > 0)
foc = base[base.party.isin(['CDU', 'SPD', 'GRUENE', 'LINKE', 'FDP', 'AfD', 'FW']) & ~base.government]
for c in ['merge_flag', 'self_reference_conflict', 'analysis_ok']:
    print(f'  {c} (focal, non-government, quarters -8..8) before/after:', foc.groupby('post')[c].mean().round(4).to_dict())
print('  government share before/after:', base.groupby('post').government.mean().round(4).to_dict())

print('== 4 interjections linked')
i = pd.read_csv(f'{corpus}/interjections.csv.gz', usecols=['state', 'speech_id'], low_memory=False)
print(i.speech_id.notna().groupby(i.state).mean().round(3).to_dict(), 'overall', round(i.speech_id.notna().mean(), 3))

s = ok[ok.date.between(LO, HI)].groupby('state').sample(60, random_state=41).copy()
s.loc[s.state == 'Bayern', 'Period'] -= 1
s[['speech_id', 'state', 'Period', 'Session', 'date', 'party', 'speaker_name', 'word_count', 'window', 'text']].to_csv(out, index=False)
print('== 5 sample of', len(s), 'written to', out)

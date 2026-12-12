"""Party of every government speaker (ministers, state secretaries, senators), 16 Landtage.
By default for the corpus to March 2020 with spec/state_timeline_2008_2019.json; CABINET_CORPUS and CABINET_TIMELINE set
another corpus and timeline (the corpus from April 2020 uses state_timeline_2020_2026.json).

  python3 build_cabinet_roster.py candidates   # step 1: people on the German Wikipedia cabinet/senate pages + Wikidata party
  python3 build_cabinet_roster.py match        # step 2: match the corpus's government speakers to them

Step 1 writes data/cabinet_roster/candidates.csv: state, cabinet page, person, Wikidata id, party memberships with dates.
Step 2 writes data/cabinet_roster/speakers.csv: one row per (state, speaker_name) flagged as government in the corpus,
with the matched person, party at the time of speaking, how it was matched, and a status for anything left to check by hand.
Sources are public (de.wikipedia.org, wikidata.org). Raw API answers are cached in data/cabinet_roster/cache/.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'data/cabinet_roster'
CACHE = OUT / 'cache'
UA = {'User-Agent': 'thesis-research-script/1.0 (academic use)'}
# The corpus from April 2020 sets these two (its own corpus and spec/state_timeline_2020_2026.json).
CORPUS = Path(os.environ.get('CABINET_CORPUS', Path.home() / 'thesis-data/corpus_clean_v5_2026-11-12/speeches.csv.gz'))
TIMELINE_FILE = BASE.parents[1] / 'spec' / os.environ.get('CABINET_TIMELINE', 'state_timeline_2008_2019.json')
# heads of government in office at some point between 2009 and March 2020 (timeline file plus the two it lacks)
EXTRA_HEADS = {'Baden-Württemberg': ['Oettinger'], 'Thüringen': ['Kemmerich', 'Althaus'], 'Saarland': ['Müller']}
SENATE = {'Berlin', 'Hamburg', 'Bremen'}   # city states: 'Senat X', elsewhere 'Kabinett X'
PARTY = {'Christlich Demokratische Union Deutschlands': 'CDU', 'Christlich-Soziale Union in Bayern': 'CDU',
         'Sozialdemokratische Partei Deutschlands': 'SPD', 'Bündnis 90/Die Grünen': 'GRUENE', 'Die Linke': 'LINKE',
         'Freie Demokratische Partei': 'FDP', 'Freie Wähler Bayern': 'FW', 'Freie Wähler': 'FW',
         'Südschleswigscher Wählerverband': 'other', 'Linkspartei.PDS': 'LINKE', 'Partei des Demokratischen Sozialismus': 'LINKE',
         'Alternative für Deutschland': 'AfD', 'Bündnis Sahra Wagenknecht': 'BSW',
         'Bündnis Soziale Gerechtigkeit und Wirtschaftliche Vernunft': 'BSW',   # the name Wikidata shows for the BSW since its renaming in 2026
         'Bündnis Sahra Wagenknecht – Vernunft und Gerechtigkeit': 'BSW', 'Bündnis Sahra Wagenknecht – Für Vernunft und Gerechtigkeit': 'BSW',
         'Partei für Arbeit, Rechtsstaat, Tierschutz, Elitenförderung und basisdemokratische Initiative': 'other'}


def api(params, host='de.wikipedia.org'):
    key = hashlib.md5((host + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    f = CACHE / f'{key}.json'
    if f.exists():
        return json.loads(f.read_text())
    url = f'https://{host}/w/api.php?' + urllib.parse.urlencode({**params, 'format': 'json'})
    for attempt in range(7):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
            f.write_text(json.dumps(r)); time.sleep(1.0)
            return r
        except Exception:
            time.sleep(5 * 2 ** attempt)
    raise RuntimeError(url)


def cabinet_pages():
    tl = json.loads(TIMELINE_FILE.read_text())
    pages = []
    for s in tl['states']:
        heads = {g['head'].split()[-1] for g in s['governments']} | set(EXTRA_HEADS.get(s['state'], []))
        for h in sorted(heads):
            for kind in (['Senat'] if s['state'] in SENATE else ['Kabinett']):
                r = api({'action': 'query', 'list': 'prefixsearch', 'pssearch': f'{kind} {h}', 'pslimit': 20})
                for x in r['query']['prefixsearch']:
                    if re.fullmatch(rf'{kind} {re.escape(h)}( [IVX]+)?', x['title']):
                        pages.append((s['state'], x['title']))
    return sorted(set(pages))


def candidates():
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = []
    for state, page in cabinet_pages():
        cont = {}
        while True:  # linked pages with their Wikidata id in one call per 500 links
            r = api({'action': 'query', 'generator': 'links', 'titles': page, 'gplnamespace': 0, 'gpllimit': 500,
                     'prop': 'pageprops', 'ppprop': 'wikibase_item', 'redirects': 1, **cont})
            alias = {}
            for x in r.get('query', {}).get('redirects', []):   # former names, e.g. Birgit Keller -> Birgit Pommer
                alias.setdefault(x['to'], []).append(x['from'])
            for p in r.get('query', {}).get('pages', {}).values():
                q = p.get('pageprops', {}).get('wikibase_item')
                if q:
                    rows.append(dict(state=state, cabinet=page, person=p['title'], qid=q, aliases='|'.join(alias.get(p['title'], []))))
            if 'continue' not in r:
                break
            cont = {k: v for k, v in r['continue'].items()}
    c = pd.DataFrame(rows).drop_duplicates(['state', 'cabinet', 'person'])
    ent, party_qids = {}, set()
    qids = sorted(set(c.qid))
    for i in range(0, len(qids), 50):
        r = api({'action': 'wbgetentities', 'ids': '|'.join(qids[i:i + 50]), 'props': 'claims|labels', 'languages': 'de'}, host='www.wikidata.org')
        for q, e in r.get('entities', {}).items():
            cl = e.get('claims', {})
            human = any(x['mainsnak'].get('datavalue', {}).get('value', {}).get('id') == 'Q5' for x in cl.get('P31', []))
            mem = []
            for x in cl.get('P102', []):
                pid = x['mainsnak'].get('datavalue', {}).get('value', {}).get('id')
                qual = x.get('qualifiers', {})
                d = lambda k: (qual.get(k, [{}])[0].get('datavalue', {}).get('value', {}).get('time', '') or '')[1:11]
                if pid:
                    mem.append((pid, d('P580'), d('P582'))); party_qids.add(pid)
            ent[q] = (human, mem)
    labels = {}
    pq = sorted(party_qids)
    for i in range(0, len(pq), 50):
        r = api({'action': 'wbgetentities', 'ids': '|'.join(pq[i:i + 50]), 'props': 'labels', 'languages': 'de'}, host='www.wikidata.org')
        labels.update({q: e.get('labels', {}).get('de', {}).get('value', q) for q, e in r['entities'].items()})
    c['human'] = c.qid.map(lambda q: ent.get(q, (False, []))[0])
    c['memberships'] = c.qid.map(lambda q: json.dumps([(labels.get(p, p), PARTY.get(labels.get(p, p), 'other'), a, b)
                                                       for p, a, b in ent.get(q, (False, []))[1]], ensure_ascii=False))
    c = c[c.human]
    c.to_csv(OUT / 'candidates.csv', index=False)
    print(len(c), 'people from', c.cabinet.nunique(), 'cabinet pages;', (c.memberships == '[]').sum(), 'without a party in Wikidata')


STOP = {'Herr', 'Frau', 'Dr.', 'Prof.', 'von', 'van', 'de', 'der'}


def surname(name):
    toks = [t for t in re.sub(r'[,:()]', ' ', str(name)).split() if t not in STOP and not t.endswith('.')]
    return toks[-1] if toks else ''


def party_at(memberships, date):
    ms = json.loads(memberships)
    hit = [m for m in ms if (not m[2] or m[2] <= date) and (not m[3] or m[3] >= date)]
    codes = sorted({m[1] for m in (hit or ms)})
    return '|'.join(codes) if codes else ''


TIMELINE = json.loads(TIMELINE_FILE.read_text())


def gov_at(state, date):
    gs = sorted(next(s for s in TIMELINE['states'] if s['state'] == state)['governments'], key=lambda g: g['from'])
    gs = [g for g in gs if g['from'] <= date]
    return {('CDU' if x == 'CSU' else x) for x in (gs[-1]['parties'] if gs else [])}


def match():
    c = pd.read_csv(OUT / 'candidates.csv')
    def surnames(row):
        names = [row.person] + [a for a in str(row.aliases if isinstance(row.aliases, str) else '').split('|') if a]
        out = set()
        for n in names:
            sn = surname(re.sub(r'\s*\(.*\)$', '', n)); out |= {sn, *sn.split('-')}
        return out
    c['surs'] = c.apply(surnames, axis=1)
    c = c[c.memberships.map(lambda m: m == '[]' or any(x[1] != 'other' for x in json.loads(m)))]  # drop non-German namesakes
    d = pd.read_csv(CORPUS, low_memory=False, usecols=['state', 'date', 'party', 'government', 'speaker_name', 'word_count'])
    g = d[d.government].copy()
    sp = g.groupby(['state', 'speaker_name']).agg(turns=('date', 'size'), long=('word_count', lambda w: int((w >= 300).sum())),
                                                 first=('date', 'min'), last=('date', 'max'),
                                                 corpus_party=('party', lambda s: s.value_counts().index[0])).reset_index()
    rows = []
    for r in sp.itertuples():
        s = surname(r.speaker_name)
        m = c[(c.state == r.state) & c.surs.map(lambda x: s in x)].drop_duplicates('qid')
        first = re.sub(r'^(Herr|Frau)\s+', '', str(r.speaker_name)).split()
        if len(m) > 1 and len(first) > 1:            # several people with this surname: use the first name if given
            m2 = m[[any(t in p for t in first[:-1] if len(t) > 2) for p in m.person]]
            m = m2 if len(m2) else m
        if len(m) == 1:
            p = party_at(m.memberships.iloc[0], str(r.first))
            ps = [x for x in p.split('|') if x and x != 'other'] or ([p] if p else [])
            if len(ps) > 1:
                coal = [x for x in ps if x in gov_at(r.state, str(r.first))]
                ps = coal if len(coal) == 1 else ([r.corpus_party] if r.corpus_party in ps else ps)
            p = '|'.join(ps)
            status = 'ok' if p and '|' not in p else ('several parties' if '|' in p else 'no party in Wikidata')
            rows.append(dict(**r._asdict(), person=m.person.iloc[0], qid=m.qid.iloc[0], wiki_party=p, status=status))
        else:
            rows.append(dict(**r._asdict(), person='; '.join(m.person) if len(m) else '', qid='', wiki_party='',
                             status='ambiguous' if len(m) else 'not on cabinet pages'))
    out = pd.DataFrame(rows).drop(columns='Index')
    out['agrees_with_corpus'] = [(w == cp) if cp != 'other' and w else None for w, cp in zip(out.wiki_party, out.corpus_party)]
    out.to_csv(OUT / 'speakers.csv', index=False)
    print(out.status.value_counts().to_dict())
    print('long turns by status:', out.groupby('status').long.sum().to_dict())
    print('corpus party vs Wikidata where both known:', out.agrees_with_corpus.value_counts(dropna=True).to_dict())


if __name__ == '__main__':
    {'candidates': candidates, 'match': match}[sys.argv[1]]()

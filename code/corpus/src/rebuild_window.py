#!/usr/bin/env python3
"""Rebuild every sitting of a state in the corpus window from the official protocols.

Sitting numbers and dates come from the corpus cache (validation_corpus_audit.py). Each rebuilt
sitting is compared with SpeakGer's words for the same sitting; sittings whose rebuild has less
than MIN_RATIO of SpeakGer's words (a parser or download failure) are left out, so SpeakGer stays
the fallback for them. Writes data/rebuilt/<state>.csv (merged) and a QA table next to it.

  python3 rebuild_window.py Hessen [--terms 19 20] [--probe]     # --probe: one sitting per term
  python3 rebuild_window.py Hessen --reparse    # parse the sittings already in data/rebuilt/Hessen.csv again
                                                # and check them against that file
"""
import argparse, json
import pandas as pd
import rebuild_protocols as rp
from config import PIPELINE, SPEAKGER
from speakger import OFFSET

CACHE = os.path.expanduser(os.environ.get('CORPUS_CACHE', '~/thesis-data/corpus_2009_2020q1_2026-11-12')) + '/'
MIN_RATIO = 0.75     # crude: a protocol can legitimately be shorter if SpeakGer duplicated text


def canon(p):
    from fix_speaker_labels import party_of
    return {'CSU': 'CDU'}.get(party_of(p), party_of(p))


def speakger_words(st):
    r = pd.read_pickle(CACHE + st + '.pkl')
    r = r[(r.source_kind == 'speakger') & (r.Interjection != True) & (r.Chair != True)]
    w = r.Speech.fillna('').str.split().str.len()
    by_party = w.groupby([r.Period, r.Session, r.Party.map(canon)]).sum()
    return w.groupby([r.Period, r.Session]).sum(), r.drop_duplicates(['Period', 'Session']).set_index(['Period', 'Session']).Date, by_party


FOCAL = ['CDU', 'SPD', 'GRUENE', 'LINKE', 'FDP', 'AfD']


def missing_parties(rebuilt, sg_party, period, s):
    """Focal parties with at least 5% of SpeakGer's words in this sitting but under a quarter of
    that share in the rebuild: a party label the parser does not know (e.g. Berlin's "(Grüne)")."""
    try:
        sg = sg_party.loc[(period, s)]
    except KeyError:
        return []
    sg = sg / sg.sum()
    u = rebuilt[(~rebuilt.Chair) & (~rebuilt.Interjection)]
    rb = u.Speech.str.split().str.len().groupby(u.Party.map(canon)).sum()
    rb = rb / rb.sum()
    return [p for p in FOCAL if sg.get(p, 0) >= 0.05 and rb.get(p, 0) < 0.25 * sg.get(p, 0)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('state'); ap.add_argument('--terms', nargs='*', type=int); ap.add_argument('--probe', action='store_true')
    ap.add_argument('--reparse', action='store_true')
    a = ap.parse_args()
    off = OFFSET.get(a.state, 0)
    if a.reparse:      # baseline = the rebuilt version already accepted (SpeakGer rows are gone from the cache)
        old = pd.read_csv(PIPELINE / 'data' / 'rebuilt' / f'{a.state}.csv', low_memory=False)
        old = old[old.Date.astype(str).between('2009-01-01', '2020-03-31')]
        u = old[(old.Chair.astype(str) == 'False') & (old.Interjection.astype(str) == 'False')]
        w = u.Speech.fillna('').str.split().str.len()
        words = w.groupby([u.Period, u.Session]).sum()
        dates = old.drop_duplicates(['Period', 'Session']).set_index(['Period', 'Session']).Date
        sg_party = w.groupby([u.Period, u.Session, u.Party.map(canon)]).sum()
    else:
        words, dates, sg_party = speakger_words(a.state)
    qa, out = [], []
    for period in sorted({p for p, _ in dates.index}):
        term = period - off
        if a.terms and term not in a.terms:
            continue
        sess = sorted(s for p, s in dates.index if p == period)
        if a.probe:
            sess = sess[len(sess) // 2:len(sess) // 2 + 1]
        for s in sess:
            d = str(dates[(period, s)])[:10]
            try:
                r = rp.build(a.state, term, [int(s)], SPEAKGER, {int(s): d})
            except Exception as e:
                qa.append(dict(term=term, session=s, date=d, ok=False, note=str(e)[:80])); continue
            u = r[(~r.Chair) & (~r.Interjection)]
            rw, sw = int(u.Speech.str.split().str.len().sum()), int(words.get((period, s), 0))
            ratio = rw / sw if sw else float('nan')
            miss = missing_parties(r, sg_party, period, s)
            ok = bool((sw == 0 or ratio >= MIN_RATIO) and not miss)
            qa.append(dict(term=term, session=s, date=d, rebuilt_words=rw, speakger_words=sw, ratio=round(ratio, 3),
                           speakers=int(u.Name.nunique()), other_share=round((u.Party == "['other']").mean(), 3),
                           missing='|'.join(miss), ok=ok))
            print(qa[-1], flush=True)
            if ok and not a.probe:
                out.append(r)
    q = pd.DataFrame(qa)
    if a.probe:
        return
    q.to_csv(PIPELINE / 'data' / 'rebuilt' / f'{a.state}_qa.csv', index=False)
    if out:
        d = pd.concat(out, ignore_index=True)
        f = PIPELINE / 'data' / 'rebuilt' / f'{a.state}.csv'
        if f.exists():
            old = pd.read_csv(f, low_memory=False)
            keep = ~pd.Series(list(zip(old.Period, old.Session))).isin(set(zip(d.Period, d.Session))).values
            d = pd.concat([old[keep], d], ignore_index=True)
        d.sort_values(['Period', 'Session'], kind='stable').to_csv(f, index=False)
        print('wrote', len(d), 'rows;', int(q.ok.sum()), 'of', len(q), 'sittings ok')


if __name__ == '__main__':
    main()

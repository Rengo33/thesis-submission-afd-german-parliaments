"""Role and party of government speakers, the analysis flags and the 50-99-word sample.

  python3 apply_cabinet_roster.py <corpus dir from clean_corpus.py> <out_dir>

clean_corpus.py leaves ministers, state secretaries and senators out of the analysis sample, and many of them carry no
party (`other`), because the protocol prints the office, not the party. This script fills their party from
data/cabinet_roster/speakers.csv (Wikipedia cabinet pages + Wikidata, built by build_cabinet_roster.py), in this order:
  1. Wikidata party at the date of the first speech (status ok);
  2. MANUAL below (cases the lookup could not settle);
  3. the party the corpus already has, if any (kept in party_v5 for all rows);
  4. otherwise `none` (non-party or unknown).
New columns: role (government / mp), party_source. analysis_ok counts MPs only. analysis_ok_incl_gov is the same rule
with government speakers included when their party is focal: the sample for the "all speeches, role estimated"
specification. The self-reference check is recomputed for government rows.

Length cut: analysis_ok and analysis_ok_incl_gov use MIN_WORDS = 100; analysis_ok_300 / analysis_ok_incl_gov_300 apply
the same rule with 300 words, for comparison. robust_short_50_99 marks a random sample of SHORT_N turns of 50-99 words
in the DiD window that pass every other rule (government speakers included, as in the main sample). They are scored as
well, for the robustness check on what the cut removes. Scoring input: analysis_ok_incl_gov | robust_short_50_99.
Writes speeches.csv.gz, interjections.csv.gz and government_speakers.csv to out_dir.
"""
import shutil
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
ROSTER = BASE / 'data/cabinet_roster/speakers.csv'
FOCAL = {'CDU', 'SPD', 'GRUENE', 'LINKE', 'FDP', 'AfD', 'FW', 'BSW'}   # BSW sits from 2024
MIN_WORDS = 100                      # minimum turn length; same value in clean_corpus.py
SHORT_BAND = (50, 99)                # robustness: turns just below the cut
SHORT_N, SHORT_SEED = 3000, 20261120
# (state, speaker_name as in the corpus) -> party. Checked against the persons' Wikipedia articles.
MANUAL = {
    ('Bremen', 'Jürgens-Pieper'): 'SPD',                    # Renate Jürgens-Pieper, SPD senator (earlier Greens)
    ('Schleswig-Holstein', 'Anke Spoorendonk'): 'other',    # SSW
    ('Rheinland-Pfalz', 'Frau Alt'): 'GRUENE',              # Irene Alt, minister 2011-2016 (not Denis Alt, SPD, later)
    ('Baden-Württemberg', 'Integration Bilkay Öney'): 'SPD',  # minister 2011-2016 for the SPD (earlier Greens in Berlin)
    ('Berlin', 'Dr. Heidi Knake-Werner'): 'LINKE',          # senator for Die Linke (earlier SPD)
    ('Saarland', 'Müller'): 'CDU',                           # Peter Müller, minister-president
    ('Brandenburg', 'Justiz Hoffmann'): 'CDU',               # Susanne Hoffmann, minister of justice 2019-2024 (not Gordon Hoffmann)
}


def main(src: Path, out: Path):
    d = pd.read_csv(src / 'speeches.csv.gz', low_memory=False)
    r = pd.read_csv(ROSTER)
    r['final'] = [MANUAL.get((s, n)) for s, n in zip(r.state, r.speaker_name)]
    src_col = []
    for i, x in r.iterrows():
        if x.status == 'ok':
            r.at[i, 'final'] = x.wiki_party; src_col.append('wikidata')
        elif (x.state, x.speaker_name) in MANUAL:
            src_col.append('manual')
        elif isinstance(x.corpus_party, str) and x.corpus_party != 'other':
            r.at[i, 'final'] = x.corpus_party; src_col.append('corpus')
        else:
            r.at[i, 'final'] = 'none'; src_col.append('none')
    r['source'] = src_col
    m = r.set_index(['state', 'speaker_name'])
    g = d.government.fillna(False).astype(bool)
    key = list(zip(d.state[g], d.speaker_name[g]))
    d['party_v5'] = d.party
    d.loc[g, 'party'] = [m.final.get(k, 'none') for k in key]
    d['party_source'] = 'protocol'
    d.loc[g, 'party_source'] = [m.source.get(k, 'none') for k in key]
    d['role'] = g.map({True: 'government', False: 'mp'})
    srp = d.self_reference_party
    d.loc[g, 'self_reference_conflict'] = srp[g].notna() & (srp[g] != d.party[g])
    def rule(min_words):
        return (d.kind.isin(['speech', 'split']) & ~d.toc & d.word_count.ge(min_words) & d.party.isin(FOCAL) & ~d.merge_flag
                & ~d.self_reference_conflict.fillna(False).astype(bool) & ~d.owner_unresolved.fillna(False).astype(bool)
                & ~d.hand_excluded.fillna(False).astype(bool) & ~d.duplicated('speech_id'))
    base300 = rule(300)
    # The input's analysis_ok must match the rule of clean_corpus.py, with either 300 words or MIN_WORDS.
    assert ((d.analysis_ok == (base300 & ~g)).all() or (d.analysis_ok == (rule(MIN_WORDS) & ~g)).all()), \
        'analysis_ok rule drifted from clean_corpus.py'
    d['analysis_ok_300'] = base300 & ~g
    d['analysis_ok_incl_gov_300'] = base300
    base = rule(MIN_WORDS)
    d['analysis_ok'] = base & ~g
    d['analysis_ok_incl_gov'] = base
    pool = rule(SHORT_BAND[0]) & d.word_count.le(SHORT_BAND[1]) & d.window.eq('did')
    pick = d[pool].sample(min(SHORT_N, int(pool.sum())), random_state=SHORT_SEED).index
    d['robust_short_50_99'] = False
    d.loc[pick, 'robust_short_50_99'] = True
    out.mkdir(parents=True, exist_ok=True)
    cols = [c for c in d.columns if c != 'text'] + ['text']
    d[cols].to_csv(out / 'speeches.csv.gz', index=False)
    shutil.copy(src / 'interjections.csv.gz', out / 'interjections.csv.gz')
    r.to_csv(out / 'government_speakers.csv', index=False)
    G = d[g & d.kind.isin(['speech', 'split']) & d.word_count.ge(MIN_WORDS)]
    print(f'government turns ({MIN_WORDS}+ words) by party source:', G.party_source.value_counts().to_dict())
    print('their party:', G.party.value_counts().to_dict())
    print(f'min words {MIN_WORDS}: analysis_ok', int(d.analysis_ok.sum()), '| analysis_ok_incl_gov', int(d.analysis_ok_incl_gov.sum()))
    print('300 words (old): analysis_ok', int(d.analysis_ok_300.sum()), '| analysis_ok_incl_gov', int(d.analysis_ok_incl_gov_300.sum()))
    print(f'robust_short_50_99: {int(d.robust_short_50_99.sum())} of {int(pool.sum())} eligible turns (DiD window)')
    print('scoring input (analysis_ok_incl_gov | robust_short_50_99):', int((d.analysis_ok_incl_gov | d.robust_short_50_99).sum()))


if __name__ == '__main__':
    main(Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser())

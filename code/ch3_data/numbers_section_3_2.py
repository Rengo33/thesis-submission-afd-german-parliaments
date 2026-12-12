"""Numbers in the text of Section 3.2 (state and federal parliaments), each printed next to the value the thesis gives.

Records: data/ of the deposit (data/prepare/data.py). Selection and samples: the scored speech tables. Governing
parties at each date: the coalition timelines in spec/ (as in code/build_db.py).
"""
import bisect
import json

import pandas as pd

from common import save, state_speeches, true
from config import DATA, ESTABLISHED, SPEC

EIGHT = ESTABLISHED + ["AfD", "BSW"]
lines = []


def report(label, value, thesis):
    lines.append(f"{label:<78} {value:>14}   thesis: {thesis}")


# Building the dataset (Section 3.2.1) and the selection rules (Section 3.2.3)
records = pd.read_csv(DATA / "data/contributions_state.csv.gz", low_memory=False)
for c in ("merge_flag", "self_reference_conflict", "duplicate_text", "eligible"):
    records[c] = true(records[c])
sittings = pd.read_csv(DATA / "data/sittings.csv.gz")
report("state parliaments: sittings", f"{sittings.chamber.eq('state').sum():,}", "about 6,800")
report("state parliaments: contributions", f"{len(records):,}", "about 665,000")
short = records.word_count < 100
report("contributions under 100 words: share of contributions", f"{100 * short.mean():.1f}%", "about a quarter")
report("contributions under 100 words: share of words", f"{100 * records.word_count[short].sum() / records.word_count.sum():.1f}%", "just over two percent")

government = records[records.role.eq("government") & records.word_count.ge(100)]
report("government speeches of 100+ words without a party", f"{100 * government.party.eq('none').mean():.1f}%", "about three percent")

# the two attribution checks, on speeches of 100+ words by the eight party groups, government members included
checked = records[records.word_count.ge(100) & records.party.isin(EIGHT) & records.kind.eq("speech") & ~records.duplicate_text]
flagged = checked.merge_flag | checked.self_reference_conflict
report("removed by the two attribution checks", f"{100 * flagged.mean():.2f}%", "2.6 percent")
in_window = checked.window.eq("did")
report("  in the year before entry", f"{100 * flagged[in_window & checked.event_quarter.lt(0)].mean():.2f}%", "2.6 percent")
report("  in the year after entry", f"{100 * flagged[in_window & checked.event_quarter.gt(0)].mean():.2f}%", "2.2 percent")
copies = records[records.word_count.ge(100) & records.party.isin(EIGHT) & records.duplicate_text & ~records.eligible
                 & ~records.merge_flag & ~records.self_reference_conflict]
report("identical speeches removed as copies", f"{len(copies):,}", "26")

# Samples for the analysis (Section 3.2.4)
speeches = state_speeches(["speech_id", "state", "date", "party", "role", "event_quarter", "analysis_ok", "analysis_ok_incl_gov", "robust_short_50_99", "scored"])
eligible = speeches[speeches.analysis_ok_incl_gov]
report("eligible contributions, state parliaments", f"{len(eligible):,}", "about 453,000")
report("  share of all contributions", f"{100 * len(eligible) / len(records):.1f}%", "68 percent")
report("  by government members", f"{eligible.role.eq('government').sum():,}", "about 90,000")
report("  by members of parliament (analysis sample)", f"{speeches.analysis_ok.sum():,}", "363,000")

cabinets = {}
for f in ("state_timeline_2008_2019.json", "state_timeline_2020_2026.json"):
    for s in json.loads((SPEC / f).read_text())["states"]:
        cabinets.setdefault(s["state"], []).extend((g["from"], {"CDU" if p == "CSU" else p for p in g["parties"]}) for g in s["governments"])
cabinets = {s: sorted(g, key=lambda x: x[0]) for s, g in cabinets.items()}


def governing(state, date):
    terms = cabinets[state]
    i = bisect.bisect_right([start for start, _ in terms], date) - 1
    return terms[max(i, 0)][1]


in_government = [p in governing(s, d) for p, s, d in zip(eligible.party, eligible.state, eligible.date.str[:10])]
report("governing parties' speeches given by their members of parliament", f"{100 * eligible[in_government].role.eq('mp').mean():.1f}%", "almost two thirds")

entry = speeches[speeches.analysis_ok & speeches.scored & speeches.event_quarter.between(-4, 4) & speeches.event_quarter.ne(0)]
report("entry sample: speeches", f"{len(entry):,}", "about 41,000")
report("entry sample: speeches by the established parties", f"{entry.party.isin(ESTABLISHED).sum():,}", "about 37,000")

# speeches of 50 to 99 words: how often they name another established party (scored sample)
pairs = pd.read_csv(DATA / "state/pair.csv.gz", usecols=["speech_id", "party", "target"])
names_other = set(pairs.speech_id[pairs.target.isin(ESTABLISHED) & pairs.target.ne(pairs.party)])
scored = speeches[speeches.scored & speeches.party.isin(ESTABLISHED)]
report("speeches of 50-99 words naming another established party", f"{100 * scored[scored.robust_short_50_99].speech_id.isin(names_other).mean():.1f}%", "fewer than one in ten")
report("speeches of 100+ words naming another established party", f"{100 * scored[scored.analysis_ok].speech_id.isin(names_other).mean():.1f}%", "about half")

# Federal parliament data (Section 3.2.5)
federal = pd.read_csv(DATA / "federal/speech.csv.gz", usecols=["role", "main_sample"])
federal = federal[federal.main_sample.eq(1)]
report("federal parliament: eligible speeches", f"{len(federal):,}", "about 104,000")
report("federal parliament: by members of parliament", f"{federal.role.eq('mp').sum():,}", "about 92,000")

save("\n".join(lines), "numbers_section_3_2.txt")

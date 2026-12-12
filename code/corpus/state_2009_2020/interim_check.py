"""Check of a new build against a baseline build. Catches unintended changes, such as a ministry name read into the
speaker name ("Verkehr und Infrastruktur Winfried Hermann" instead of the minister), which hides the minister's party
from the government list.

  python3 interim_check.py rows  <new rebuilt csv or speeches.csv.gz> <baseline: pkl, csv or speeches.csv.gz> [--state S]
  python3 interim_check.py final <new speeches.csv.gz> <baseline speeches.csv.gz or meta_v5_2.csv.gz>

rows:  per state, speaker names that are new (with row counts), names that are not names, and word shares by role and party.
final: per state, turns, turns in the scoring set, government turns without a party, party counts.
Every line that needs a look starts with WARN. Thresholds are deliberately low: a WARN is a reason to read, not a verdict.
"""
import re, sys
import pandas as pd

ODD = re.compile(r"\b(?:und|für|des|der Staatskanzlei|Angelegenheiten|Ministerium|Infrastruktur|Landwirtschaft|Integration|Wirtschaft|"
                 r"Finanzen|Inneres|Justiz|Kultus|Soziales|Umwelt|Verkehr|Bildung|Gesundheit|Digitalisierung|Regierungsbank)\b")
PART = {"von", "van", "vom", "zu", "zum", "zur", "der", "den", "de", "di", "da", "ter", "ten", "h.c.", "habil."}


def load_rows(path, state=None):
    """Return state, name, role, party, words for every row (rebuilt csv, cache pkl or cleaned speeches)."""
    if path.endswith(".pkl"):
        d = pd.read_pickle(path)
    else:
        d = pd.read_csv(path, low_memory=False)
    if "speaker_name" in d:                        # cleaned speeches
        out = pd.DataFrame(dict(state=d.state, name=d.speaker_name.astype(str), role=d.government.map({True: "gov", False: "mp"}),
                                party=d.party.astype(str), words=d.word_count))
    else:                                          # parsed rows
        if "state" not in d:
            d["state"] = state
        ch, ij = d.Chair.astype(str) == "True", d.Interjection.astype(str) == "True"
        gv = d.Gov.astype(str) == "True" if "Gov" in d else False
        role = pd.Series("mp", index=d.index).mask(gv, "gov").mask(ch, "chair").mask(ij, "interj")
        out = pd.DataFrame(dict(state=d.state, name=d.Name.fillna("").astype(str), role=role, party=d.Party.astype(str),
                                words=d.Speech.fillna("").str.split().str.len()))
        if "source_kind" in d:
            out = out[d.source_kind.values == "rebuilt_protocol"]
    return out[out.state == state] if state else out


def odd(n):
    w = n.split()
    return bool(ODD.search(n)) or len(w) > 6 or any(x[:1].islower() and x not in PART for x in w)


def rows(new, base, state):
    a, b = load_rows(base, state), load_rows(new, state)
    for st in sorted(set(b.state)):
        x, y = a[a.state == st], b[b.state == st]
        print(f"== {st}: rows {len(x)} -> {len(y)}")
        sp = y[y.role.isin(["mp", "gov", "chair"]) & (y.name != "")]
        old_names = set(x.name)
        new = sp[~sp.name.isin(old_names)].groupby(["role", "name"]).size().sort_values(ascending=False)
        big = new[new >= 10]
        print(f"   new speaker names: {len(new)} ({int(new.sum())} rows); with 10+ rows: {len(big)}")
        for (r, n), c in big.head(12).items():
            print(f"   {'WARN ' if c >= 20 or odd(n) else ''}new name {r}: {n!r} ({c} rows)")
        on = sp[sp.name.map(odd)].groupby(["role", "name"]).size().sort_values(ascending=False)
        on_old = x[x.name.map(odd)].name.nunique()
        print(f"   odd names: {on.index.get_level_values(1).nunique()} (baseline {on_old})")
        for (r, n), c in on.head(8).items():
            if n not in old_names:
                print(f"   WARN odd new name {r}: {n!r} ({c} rows)")
        for col in ["role", "party"]:
            s0 = x.groupby(col).words.sum() / max(1, x.words.sum()); s1 = y.groupby(col).words.sum() / max(1, y.words.sum())
            for k in sorted(set(s0.index) | set(s1.index)):
                d = 100 * (s1.get(k, 0) - s0.get(k, 0))
                if abs(d) >= 1:
                    print(f"   WARN word share {col}={k}: {100 * s0.get(k, 0):.1f}% -> {100 * s1.get(k, 0):.1f}%")


def final(new, base):
    b = pd.read_csv(new, low_memory=False, usecols=lambda c: c != "text")
    a = pd.read_csv(base, low_memory=False, usecols=lambda c: c != "text")
    sc = lambda d: (d.analysis_ok_incl_gov | d.robust_short_50_99) if "robust_short_50_99" in d else d.analysis_ok_incl_gov
    for st in sorted(set(a.state) | set(b.state)):
        x, y = a[a.state == st], b[b.state == st]
        line = []
        for lab, f in [("turns", len), ("scoring set", lambda d: int(sc(d).sum()))]:
            v0, v1 = f(x), f(y); ch = (v1 - v0) / max(1, v0)
            line.append(f"{'WARN ' if abs(ch) > 0.02 else ''}{lab} {v0} -> {v1} ({100 * ch:+.1f}%)")
        g0 = int(((x.role == "government") if "role" in x else x.government).sum()); g1 = int(((y.role == "government") if "role" in y else y.government).sum())
        n0 = int((x.party == "none").sum()); n1 = int((y.party == "none").sum())
        line.append(f"{'WARN ' if n1 > n0 * 1.2 + 20 else ''}party none {n0} -> {n1} (government turns {g0} -> {g1})")
        print(f"== {st}: " + " | ".join(line))
        p0, p1 = x.party.value_counts(normalize=True), y.party.value_counts(normalize=True)
        for k in sorted(set(p0.index) | set(p1.index)):
            if abs(p1.get(k, 0) - p0.get(k, 0)) >= 0.01:
                print(f"   WARN party share {k}: {100 * p0.get(k, 0):.1f}% -> {100 * p1.get(k, 0):.1f}%")


if __name__ == "__main__":
    st = sys.argv[sys.argv.index("--state") + 1] if "--state" in sys.argv else None
    (rows(sys.argv[2], sys.argv[3], st) if sys.argv[1] == "rows" else final(sys.argv[2], sys.argv[3]))

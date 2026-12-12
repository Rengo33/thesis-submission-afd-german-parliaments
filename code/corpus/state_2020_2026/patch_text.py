"""Two text corrections on the built corpus from April 2020, without a rebuild.
   python3 patch_text.py <speeches.csv.gz in> <speeches.csv.gz out>
1. Table-of-contents / attendance pages (spaced leaders ". . . . .", "Anwesenheit Regierungstisch") in a turn: toc=True and out of
   every analysis/scoring flag (the same rule as the table-of-contents rule in clean_corpus.py).
2. The current speaker name alone in brackets (page-top running name, Berlin "(Dr. Robbin Juhnke)") removed from the text;
   word_count follows."""
import re, sys, pandas as pd
src, dst = sys.argv[1], sys.argv[2]
TOC = re.compile(r"\.{8,}\s*\d{1,4}\b|(?:\. ){8,}|Anwesenheit Regierungstisch")
FLAGS = ["analysis_ok", "analysis_ok_300", "analysis_ok_incl_gov", "analysis_ok_incl_gov_300", "robust_short_50_99"]
n_toc = n_run = 0; first = True
for d in pd.read_csv(src, chunksize=20000, low_memory=False):
    t = d.text.fillna("")
    new = [re.sub(r"\(" + re.escape(n) + r"\)\s*", "", x) if isinstance(n, str) and n and ("(" + n + ")") in x else x
           for n, x in zip(d.speaker_name, t)]
    ch = pd.Series(new, index=d.index) != t
    n_run += int(ch.sum()); d["text"] = new
    d.loc[ch, "word_count"] = d.loc[ch, "text"].str.split().str.len()
    toc = d.text.fillna("").str.contains(TOC) & ~d.toc.astype(bool)
    n_toc += int((toc & (d.analysis_ok_incl_gov | d.robust_short_50_99)).sum())
    d.loc[toc, "toc"] = True
    for f in FLAGS:
        d.loc[toc, f] = False
    d.to_csv(dst, mode="w" if first else "a", header=first, index=False, compression="gzip"); first = False
print("running names removed in", n_run, "turns; toc turns taken out of the scoring set:", n_toc)

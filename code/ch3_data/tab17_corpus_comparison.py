"""Table 17 (tab:data-corpus-comparison, Appendix A): the reconstructed corpus, 2009 to March 2020, in the comparison with SpeakGer
and StateParl 2.0.

Computes the counts of the reconstructed corpus that the deposit holds: sittings, speech words and the share of
interjections linked to the contribution they interrupt (data/ of the deposit, written by data/prepare/data.py). The
SpeakGer and StateParl columns and the error rates come from the corpus checks against the raw SpeakGer and StateParl
files (code/corpus/checks/final_check.py, sp_match.py, and hand reading of the disagreements); those files are not in
the deposit, so these cells are not recomputed here.
"""
import pandas as pd

from common import save
from config import DATA

contributions = pd.read_csv(DATA / "data/contributions_state.csv.gz", usecols=["corpus", "word_count"])
sittings = pd.read_csv(DATA / "data/sittings.csv.gz")
old = sittings[sittings.corpus.eq("v5_3")]
words = contributions.word_count[contributions.corpus.eq("v5_3")].sum()
lines = [
    f"{'Sittings':<16}{len(old):>14,}   thesis: 4,329",
    f"{'Speech words':<16}{words / 1e6:>13.1f}M   thesis: 201.0 million",
    f"{'Interjections':<16}{100 * old.linked.sum() / old.interjections.sum():>13.1f}%   thesis: 92.6% linked",
]
save("\n".join(lines), "tab17_corpus_comparison.txt")

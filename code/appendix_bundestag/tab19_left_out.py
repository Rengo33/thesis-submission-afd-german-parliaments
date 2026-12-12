"""Table 20 (tab:bt-data-out, Appendix B.3): speakers left out, speeches of 100+ words.

Counted in the comparison window of the federal parliament, 22 Oct 2013 to 31 Dec 2019, on the records of the federal
corpus (data/contributions_federal.csv.gz of the deposit, written by data/prepare/data.py).
"""
import pandas as pd

from common import DATA, save

ROWS = {"presidium": "Presidium (president, vice-presidents, oldest member)",
        "other role": "Members of the Bundesrat, commissioners, civil-service state secretaries, guests",
        "no parliamentary group": "Members without a parliamentary group",
        "group not seated": "Member of a group not seated in that term"}

d = pd.read_csv(DATA / "data/contributions_federal.csv.gz", usecols=["date", "word_count", "left_out"], keep_default_na=False)
window = d[d.date.between("2013-10-22", "2019-12-31") & d.word_count.ge(100)]
counts = window.left_out.value_counts().reindex(list(ROWS)).fillna(0).astype(int)
save("\n".join(f"{ROWS[k]:<85}{n:>6,}" for k, n in counts.items()), "tab19_left_out.txt")

"""Numbers in the text of Appendix B (federal parliament data) and Table 21 (tab:bt-data-compare), each printed next to the thesis value.

Window: the speeches with scored_v6_10 = 1, 22 Oct 2013 to 2019, entry quarter left out.
The roster of government members is the hand-made build input code/corpus/federal/cabinet_parties_2013_2019.csv.
"""
import pandas as pd

from common import federal_speeches, save
from config import FOUR, ROOT

lines = []


def report(label, value, thesis):
    lines.append(f"{label:<78} {value:>12}   thesis: {thesis}")


d = federal_speeches()
window = d[d.scored_v6_10.eq(1)]
main = window[window.main_sample.eq(1)]
report("speeches of the window (found again in the extended corpus)", f"{len(window):,}", "31,463")
report("Table 21: speeches of 50 to 99 words, robustness only", f"{window.robust_short_50_99.sum():,}", "all 1,447")

roster = pd.read_csv(ROOT / "code/corpus/federal/cabinet_parties_2013_2019.csv")
report("roster: office periods", f"{len(roster)}", "108")
report("roster: persons", f"{roster.groupby(['first_name', 'last_name']).ngroups}", "107")
government = main[main.role.eq("government")]
from_roster = government[government.role_source.eq("roster")]
report("speeches without a role counted as government speeches (roster)", f"{len(from_roster):,}", "353")
report("  of them before 4 June 2014", f"{from_roster.date.lt('2014-06-04').sum():,}", "148")
report("government speeches in the sample", f"{len(government):,}", "3,054")

cut = window.chair_rule.notna()
report("speeches shortened by the chair-text cut", f"{cut.sum():,} ({100 * cut.mean():.1f}%)", "3,232 (10.3%)")
report("  share of all words removed", f"{100 * window.chair_cut_words.sum() / window.orig_word_count.sum():.1f}%", "2.0%")
report("  median cut, words", f"{window.chair_cut_words[cut].median():.0f}", "36")
four = main[main.party.isin(FOUR)]
report("  share cut, established parties before entry", f"{100 * four[four.date.between('2013-10-01', '2017-09-30')].chair_rule.notna().mean():.1f}%", "11.9%")
report("  share cut, established parties 2018 and 2019", f"{100 * four[four.date.between('2018-01-01', '2019-12-31')].chair_rule.notna().mean():.1f}%", "9.9%")

report("sample speeches with a request for an interposed question", f"{main.zq_request.sum():,}", "446")
report("sample speeches that open as an interposed question", f"{main.zq_opens.sum():,}", "78")
for label, start, end, thesis in (("Q4 2013 to Q3 2016", "2013-10-01", "2016-09-30", "0.9% to 1.2%"), ("campaign year", "2016-10-01", "2017-09-30", "0.9% to 1.2%"),
                                  ("2018", "2018-01-01", "2018-12-31", "3.0%"), ("2019", "2019-01-01", "2019-12-31", "0.9% to 1.2%")):
    report(f"  share with a request, {label}", f"{100 * main[main.date.between(start, end)].zq_request.mean():.1f}%", thesis)

save("\n".join(lines), "numbers_appendix.txt")

"""Table 26 (tab:h1a-did-supplementary), Appendix F, and the difference-in-differences numbers of Section 4.2.1 and
Chapter 5 (-9.6 in the first year, -8.5 against the year before entry, -6.5 against the second year before entry).

Each entered parliament's change (mean of its quarter cells, ch4_h1a/common.py) minus the mean change, over the same
quarters, of the parliaments not yet entered by the end of the window after entry (rows before entry: not yet entered
when the reference starts, gap 0); mean over parliaments; delete-one-parliament jackknife, t with parliaments - 1 df.

Writes out/tables/tab25_did_supplementary.txt.
"""
import common as m
from common import h1a

ROWS = [("First year after entry", "Q-1", (-1, -1), (1, 4), None),
        ("Second year after entry", "Q-1", (-1, -1), (5, 8), None),
        ("First year after entry", "Q-4 to -1", (-4, -1), (1, 4), None),
        ("First year after entry", "Q-8 to -5", (-8, -5), (1, 4), None),
        ("Before entry (Q-12 to -2)", "Q-1", (-1, -1), (-12, -2), 0),
        ("Placebo: entry one year earlier", "Q-8 to -5", (-8, -5), (-4, -1), 0)]

lines = ["Supplementary DiD, criticism among the established parties (percentage points)",
         f"{'Period':34s}{'Reference':12s}{'Estimate':>9s}{'SE':>6s}   95% interval      p      parliaments  fall"]
for period, reference, before, after, gap in ROWS:
    est, se, low, high, p, n, falls = h1a.jackknife(before, after, gap)
    lines.append(f"{period:34s}{reference:12s}{est:+9.1f}{se:6.1f}   [{low:+6.1f}, {high:+5.1f}]  {p:.3f}  {n:6d}  {falls:6d}")
print("\n".join(lines))
m.write("tab25_did_supplementary.txt", lines)

"""Table 9 (tab:validation), Section 3.4: agreement of Jev with the chat LLMs (Panel A, step 2) and with the authors (Panel B,
step 3), at the cutoffs of config.py.

Panel A: the cases of the 400 speeches on which ChatGPT and Claude agree, without the speaker's own party. Panel B: 145
speech-party pairs of the 80 new speeches without the speaker's own party, or the 80 speeches; in brackets 95 percent
intervals from 2,000 bootstrap samples of speeches.

Writes out/tables/tab09_validation.txt.
"""
import pandas as pd

from common import CUT, SPEECH_CUT, by_cutoff, save, step2, step3_results

ROWS = {"criticism": "Criticism", "hostile": "Hostile tone", "personal": "Personal criticism",
        "classifiable": "Can be placed left-right", "immigration_classifiable": "Takes a position on immigration"}
COLUMNS = ["n", "precision", "recall", "f1", "accuracy", "kappa"]

cut = CUT | SPEECH_CUT
panel_a = pd.DataFrame({ROWS[m]: by_cutoff(step2(m), [cut[m]]).iloc[0] for m in ROWS}).T[COLUMNS].astype(float)
panel_b = step3_results().loc[list(ROWS)].rename(index=ROWS)
for panel in (panel_a, panel_b):
    panel["n"] = panel.n.astype(int)
panel_b["interval"] = [f"[{lo:.2f}, {hi:.2f}]" if lo < hi else "" for lo, hi in zip(panel_b.kappa_low, panel_b.kappa_high)]

lines = ["Panel A. Step 2: ChatGPT and Claude, 400 speeches", panel_a.round(2).to_string(), "",
         "Panel B. Step 3: four authors, 80 new speeches", panel_b[COLUMNS + ["interval"]].round(2).to_string()]
save("\n".join(lines), "tab09_validation.txt")

"""Scoring input of the state corpus from April 2020 to November 2026.
   python3 make_input_state_2020_2026.py <corpus dir>
Reads <corpus dir>/speeches.csv.gz and writes <corpus dir>/jev_input_ext.csv.gz. Scoring set:
analysis_ok_incl_gov | robust_short_50_99; columns as in make_input_state_2009_2020.py plus term, with phase = extension."""
import sys, pandas as pd
D = sys.argv[1].rstrip("/") + "/"; b = pd.read_csv(D + "speeches.csv.gz", low_memory=False)
sel = b.analysis_ok_incl_gov | b.robust_short_50_99
k = ["speech_id", "text", "party", "state", "term", "date", "event_quarter", "word_count", "role", "window", "analysis_ok", "analysis_ok_incl_gov", "analysis_ok_300", "analysis_ok_incl_gov_300", "robust_short_50_99"]
m = b.loc[sel, k].reset_index(drop=True); m["phase"] = "extension"
assert m.speech_id.is_unique and m.text.notna().all() and (m.window == "extension").all()
m.to_csv(D + "jev_input_ext.csv.gz", index=False)
print("scoring input:", len(m), "| role:", m.role.value_counts().to_dict(), "| party:", m.party.value_counts().to_dict(), "| words:", int(m.word_count.sum()))

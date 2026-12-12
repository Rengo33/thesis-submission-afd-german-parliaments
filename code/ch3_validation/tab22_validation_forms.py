"""Table 23 (tab:validation-forms), Appendix D: step 3, the six forms of criticism one by one.

Each form has its own question; Jev's yes is a probability at or above the cutoff of criticism (config.CUT_CRITICISM).
145 speech-party pairs of the 80 new speeches, without the speaker's own party.

Writes out/tables/tab22_validation_forms.txt.
"""
import pandas as pd

from common import CUT, FORMS, save, scores, step3, yes

NAMES = {"policy_criticism": "Policy", "performance_criticism": "Performance", "integrity_accusation": "Lying or bad faith",
         "insult": "Insult", "ridicule": "Ridicule", "personal_abuse": "Personal abuse"}

pairs = step3()
pairs = pairs[~pairs.own]
rows = {NAMES[f]: scores(yes(pairs.p[f], CUT["criticism"]), pairs.author[f]) for f in FORMS}
t = pd.DataFrame(rows).T.rename(columns={"yes_reference": "authors", "yes_model": "jev"})
t = t[["authors", "jev", "precision", "recall", "f1", "kappa"]].astype(float)
t[["authors", "jev"]] = t[["authors", "jev"]].astype(int)
save("Step 3: the six forms of criticism, pairs with the form (authors, Jev) and agreement, 145 pairs\n" + t.round(2).to_string(),
     "tab22_validation_forms.txt")

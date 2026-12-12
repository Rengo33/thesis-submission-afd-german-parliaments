"""Section 3.4.4: the check on the rules that read applause and interjections from the records.

    python3 code/ch3_validation/txt_reactions_check.py      writes out/tables/txt_reactions_check.txt

The decision model read each stage direction and said, for each party named in it, whether that party applauds
(yes at a probability of 0.5 or more). Reported: where the rules found applause from a party, the share in which the
model agrees; where they found none from a party seated in the parliament (the speaker's own party left out), the
share in which the model sees applause. Then the hand check of 200 interjections assigned to a party.
"""
from common import FOLDER, TABLES

import pandas as pd

parser = pd.read_csv(FOLDER / "reactions_parser_check.csv")
yes = parser.p_model >= 0.5
found = parser[(parser.kind == "applause") & (parser.rules_found == 1)]
not_found = parser[(parser.rules_found == 0) & ~parser.speaker_own_party]
check = pd.read_csv(FOLDER / "interjections_check.csv")

lines = [
    f"Rules found applause from the party: the model agrees in {100 * yes[found.index].mean():.1f} percent of {len(found):,}",
    f"Rules found no applause from a seated party: the model sees applause in {100 * yes[not_found.index].mean():.1f} percent of {len(not_found):,}",
    f"Interjections read by hand: {check.correct.sum()} of {len(check)} assigned to the right party",
    *[f"  error: {e}" for e in check.error[~check.correct]],
]
TABLES.mkdir(parents=True, exist_ok=True)
(TABLES / "txt_reactions_check.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

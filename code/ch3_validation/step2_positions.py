"""Numbers of Section 3.4.2 on the positions used for H2: step 2, Jev's positions against those of the chat LLMs.

A speech enters when Jev places it (probability of a position at or above config.CUT_LEFT_RIGHT or CUT_IMMIGRATION) and
both ChatGPT and Claude place it; the reference is the mean of their two positions (0 to 4). Reported: the correlation
and mean gap, Jev's error before and after the AfD's entry (change with a 95 percent interval from 3,000 bootstrap samples
of speeches), and the party means and their change after entry (parties with at least five speeches).

Writes out/tables/step2_positions.txt.
"""
import numpy as np
import pandas as pd

from common import jev_speeches, read, save, speech_rows, speeches, yes
from config import CUT_IMMIGRATION, CUT_LEFT_RIGHT

SCALES = {"left-right": ("left_right", "classifiable", CUT_LEFT_RIGHT),
          "immigration": ("immigration_position", "immigration_classifiable", CUT_IMMIGRATION)}

codes = speech_rows(read("step2_codes"))
jev = jev_speeches()
meta = speeches(2)
rng = np.random.default_rng(1)
lines = ["Step 2: positions of Jev against the mean of ChatGPT and Claude, speeches placed by all three"]
for name, (scale, placed, cut) in SCALES.items():
    llm = codes[scale].where(codes[placed] == 1).unstack("coder")
    d = pd.DataFrame({"jev": jev[scale].where(yes(jev[placed], cut) == 1), "llms": llm.mean(axis=1, skipna=False)})
    d = d.dropna()
    d = d[d.index.isin(meta.index)]
    d["error"] = d.jev - d.llms
    d["after"] = meta.period.reindex(d.index) == "after"
    d["party"] = meta.party.reindex(d.index)
    after, before = d.error[d.after].to_numpy(), d.error[~d.after].to_numpy()
    draws = [rng.choice(after, len(after)).mean() - rng.choice(before, len(before)).mean() for _ in range(3000)]
    lines += ["", f"{name}: {len(d)} speeches, correlation {d.jev.corr(d.llms):.3f}, mean absolute gap {d.error.abs().mean():.3f}, "
                  f"Jev minus chat LLMs {d.error.mean():+.3f}",
              f"  error before entry {before.mean():+.3f}, after {after.mean():+.3f}, change {after.mean() - before.mean():+.3f} "
              f"[{np.percentile(draws, 2.5):+.3f}, {np.percentile(draws, 97.5):+.3f}]"]
    parties = d.groupby("party").agg(n=("jev", "size"), jev=("jev", "mean"), llms=("llms", "mean"))
    lines += ["  party means (five speeches or more)", parties[parties.n >= 5].sort_values("llms").round(2).to_string()]
    periods = d.groupby(["party", "after"]).agg(n=("jev", "size"), jev=("jev", "mean"), llms=("llms", "mean")).unstack()
    periods = periods[(periods["n"] >= 5).all(axis=1)]
    if len(periods):
        change = pd.DataFrame({"jev": periods.jev[True] - periods.jev[False], "llms": periods.llms[True] - periods.llms[False],
                               "n_before": periods.n[False], "n_after": periods.n[True]})
        lines += ["  change of the party mean after entry", change.round(2).to_string()]
save("\n".join(lines), "step2_positions.txt")

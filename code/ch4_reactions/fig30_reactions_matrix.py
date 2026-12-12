"""Figure 30 (ch4-fur-reactions-matrix): applause and interjections by reacting party and party of the speaker.

Section 4.4.3 and Chapter 5 (the AfD applauds the CDU/CSU and the FDP, which do not return it). All quarters with the
AfD seated; the five established parties seated in most parliaments and the AfD. Each cell: reactions of the row party
during speeches of the column party per 10,000 words, per parliament with at least 10,000 words, mean over state
parliaments (a, b) or the federal parliament (c, d). The cells are written to out/tables/fig30_reactions_matrix.txt.
"""
import numpy as np

import common as c
import style as ps

ORDER = ["LINKE", "GRUENE", "SPD", "FDP", "CDU", "AfD"]

x = c.reactions()
x = x[(x.afd_seated == 1) & x.party.isin(c.FIVE + ["AfD"]) & x.source.isin(c.FIVE + ["AfD"]) & (x.rel != "own")]
f, axs = ps.figure(height=4.7, ncols=2, nrows=2)
lines = []
for i, (chamber, name) in enumerate((("landtag", "State parliaments"), ("bundestag", "Federal parliament"))):
    d = x[x.chamber == chamber]
    for ax, y, label, cmap in ((axs[i, 0], "app", "applause", "Purples"), (axs[i, 1], "int", "interjections", "Oranges")):
        cells = c.rate(d, ["source", "party"], y, min_words=10000).groupby(["source", "party"]).mean().unstack()
        m = cells.reindex(index=ORDER, columns=ORDER)
        top = np.nanmax(m.values)
        ax.imshow(m.values, cmap=cmap, vmin=0, vmax=top * 1.05)
        ax.grid(False)
        for a in range(6):
            for b in range(6):
                v = m.values[a, b]
                if v == v:
                    ax.text(b, a, f"{v:.1f}" if v < 10 else f"{v:.0f}", ha="center", va="center", fontsize=8,
                            color="white" if v > 0.6 * top else "black")
        names = [ps.NAME[p] for p in ORDER]
        ax.set_xticks(range(6), names, rotation=45, ha="right", rotation_mode="anchor")
        ax.set_yticks(range(6), names)
        ax.tick_params(length=0)
        ax.set_title(f"({'abcd'[2 * i + (y == 'int')]}) {name}: {label}")
        ax.set_xlabel("Speaker")
        ax.set_ylabel("Reacting party")
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.axhline(4.5, color="white", lw=3)
        ax.axvline(4.5, color="white", lw=3)
        between = m.loc[c.FIVE, c.FIVE].stack().dropna()
        lines.append(f"{name}: {label} (rows: reacting party, columns: speaker); between the five established parties "
                     f"{between.min():.1f} to {between.max():.1f}, mean {between.mean():.1f}")
        lines.append(m.rename(index=ps.NAME, columns=ps.NAME).round(1).to_string())
ps.save(f, "ch4-fur-reactions-matrix", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig30_reactions_matrix.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

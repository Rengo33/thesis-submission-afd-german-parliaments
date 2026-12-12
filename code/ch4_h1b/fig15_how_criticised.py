"""Figure 15 (ch4-h1b-how): how often and with what the AfD and the other established parties are criticised, first year.

Section 4.2.2 and Chapter 5 (hostile tone in 63 against 36 percent of mentions; personal abuse in 44 against 17 percent
of critical mentions). State parliaments, mentions
by the established parties of the AfD or of another established party in the four quarters after the AfD's first
sitting. (a) Share of mentions that criticise, use hostile tone, or criticise personally; (b) among critical mentions,
the share with each of the six forms. Means over parliaments with at least 20 mentions, 95 percent t intervals.
"""
import common as c
import numpy as np
import style as ps

NAMES = {"policy_criticism": "Policy criticism", "performance_criticism": "Performance criticism",
         "integrity_accusation": "Integrity accusation", "insult": "Insult", "ridicule": "Ridicule",
         "personal_abuse": "Personal abuse"}

p = c.mentions(extra="".join(f", {form}_f" for form in c.FORMS))
p = c.first_year(p[p.target.isin(c.ESTABLISHED + ["AfD"])])
rows_a = [("Criticised", "crit"), ("Hostile tone", "hostile"), ("Personal", "personal")]
rows_b = [(NAMES[form], form + "_f") for form in c.FORMS]
panels = [(p, rows_a, "a", "How often: share of all mentions"), (p[p.crit == 1], rows_b, "b", "With what: share of critical mentions")]

f, axs = ps.figure(height=2.9, ncols=2, gridspec_kw=dict(width_ratios=[1, 1.5]))
lines = []
for ax, (base, rows, letter, title) in zip(axs, panels):
    y = np.arange(len(rows))
    groups = [("AfD", ps.PARTY["AfD"], base[base.target == "AfD"]), ("Other established parties", ps.GREY, base[base.target != "AfD"])]
    for k, (group, colour, d) in enumerate(groups):
        v = [c.tci(c.by_parliament(d, col)) for _, col in rows]
        yy = y + (-0.2 if k == 0 else 0.2)
        ax.barh(yy, [m for m, _, _ in v], 0.38, xerr=[h for _, h, _ in v], color=colour, label=group,
                error_kw=dict(lw=0.7, ecolor="0.3"), zorder=2)
        for i, (m, h, n) in enumerate(v):
            ax.text(m + h + 1.5, yy[i], f"{m:.0f}", va="center", fontsize=8)
            lines.append(f"({letter}) {rows[i][0]:22s} {group:26s} {m:5.1f} [{m - h:5.1f}, {m + h:5.1f}]  parliaments {n}")
    ax.set_yticks(y, [r[0] for r in rows])
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_xlim(0, 108)
    ax.set_xticks(range(0, 101, 20))
    ax.spines["bottom"].set_bounds(0, 100)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlabel("Share of mentions (%)")
    ps.panel(ax, letter, title)
ps.legend_above(f, ncol=2, handles=axs[0].get_legend_handles_labels()[0])
ps.save(f, "ch4-h1b-how", c.FIGURES)
c.TABLES.mkdir(parents=True, exist_ok=True)
(c.TABLES / "fig15_how_criticised.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

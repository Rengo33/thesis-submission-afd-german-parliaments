# The Entry of the AfD and the Brandmauer: How German Parliaments Reacted to a Radical-Right Challenger

Replication material for the Work Project (Nova SBE, 2026). The thesis asks how the established parties in Germany's
state parliaments reacted when the AfD entered: in how they speak about one another and about the AfD, and in what they
stand for. It analyses about 455,000 speeches from the sixteen state parliaments and the federal parliament, 2009 to
2026, each read by a validated decision model.

This repository holds every script behind the figures and tables of the thesis, the question set the model answered,
and the validation material. The data are deposited separately (see `data/README.md`).

## Results

At the AfD's entry, the line that the established parties drew towards it shows in how they speak, not in what they
stand for. All figures below are produced by the scripts of this repository; the numbers are those of the thesis.

**Around entry (Figure 9).** In the two years before and after the AfD's first sitting, criticism among the established
parties falls, criticism of the AfD is far more frequent than criticism of anyone else, and the established parties'
left-right position stays flat.

![Criticism and left-right positions around the AfD's entry, by quarter](results/readme/ch4-overview.png)

**H1a: the established parties criticise one another less (Figure 10).** In the year after entry, the share of speeches
in which an established party criticises another fell by 7.4 percentage points [-9.4, -5.3], in every one of the
sixteen state parliaments. After ordinary elections, the same measure changed by -1.0 points; against the parliaments
the AfD had not yet entered, the difference is -9.6 points.

![Change in criticism among the established parties at entry, by state parliament and against two benchmarks](results/readme/ch4-h1a-four.png)

**H1b: the AfD is criticised more often and more harshly (Figure 14).** Compared with other opposition parties, the AfD
was criticised 21 percentage points more often and mentioned with a hostile tone 27 points more often in the first year
after entry. Against the other established parties, including governing parties, mentions of the AfD take a hostile
tone in 63 against 36 percent, and criticism of it more often includes insults, ridicule and personal abuse.

![Criticism and hostile tone towards the AfD compared with three benchmarks, first year after entry](results/readme/ch4-h1b-benchmarks-first.png)

**H2: no detectable change in positions (Figure 16).** The average position of the established parties moved by a few
hundredths of a point on a scale from 0 to 4, on the left-right scale and on immigration, and none of the changes is
significant. The confidence intervals exclude changes larger than about a tenth of a point (0.11 left-right, 0.12
immigration); the CDU/CSU and the SPD are 0.88 points apart.

![Change in positions at entry, all established parties and by party](results/readme/ch4-h2-positions.png)

**The Brandmauer since entry (Figures 21 and 26).** The line has held in how the parties speak: in 2026 the AfD is
criticised at least as harshly as in its first years. Positions on immigration moved in waves in which all parties took
part: more restrictive around 2015, more open until 2022 and more restrictive again from 2023, with the CDU/CSU and the
FDP moving furthest.

![Criticism and hostile tone in mentions of the AfD and of the established parties, 2018-2026](results/readme/ch4-bm-hold.png)

![Positions by party, state parliaments, 2009-2026](results/readme/ch4-bm-positions-lt.png)

The evidence is descriptive: the estimates are associations with the AfD's entry, not causal effects.

## Reproduce

```bash
pip install -r requirements.txt          # tested with Python 3.14
Rscript -e 'install.packages("HonestDiD", repos="https://cloud.r-project.org")'   # Figure 41 only; tested with 0.2.8
bash data/get_data.sh                    # or: export THESIS_DATA=/path/to/the/unpacked/deposit
bash run_all.sh                          # about six minutes
```

`run_all.sh` builds the analysis database (`code/build_db.py`) and then runs every script. Figures are written to
`out/figures/` under the file names the thesis uses, tables and the numbers cited in the text to `out/tables/`.
`results/` holds the same outputs from a clean run, to compare against.
At the end, `run_all.sh` runs `verify_outputs.py`, which checks that every expected figure exists and that every table
matches `results/tables/` exactly. Figure layout can differ slightly between Matplotlib versions.

Single scripts run from the repository root, for example `python3 code/ch4_h1a/fig10_by_parliament.py` (after
`code/build_db.py` has run once).

## Where everything is

`MANIFEST.csv` lists every script with the figures, tables and text numbers it produces, and its status against
the submitted thesis.

From Table 19 on, the numbers in script and output file names are one lower than in the thesis, because a table was added
to Appendix A late (Table 19, sources for the governing parties; it has no script). For example, `tab19_left_out.py`
produces Table 20. The descriptions in `MANIFEST.csv` and in the scripts use the numbers of the thesis.

| Folder | Thesis | Contents |
|---|---|---|
| `code/schematics/` | Figures 1, 2, 4, 5, 33 | schematic figures |
| `code/ch3_data/` | Section 3.2, Appendix A | the data: speech counts, entry sample, corpus comparison |
| `code/ch3_validation/` | Section 3.4, Appendix D | the three validation steps, cutoffs, provider comparison, reactions check |
| `code/ch4_overview/` | Section 4.1 | overview |
| `code/ch4_h1a/` | Section 4.2.1 | H1a: criticism among the established parties at entry |
| `code/ch4_h1b/` | Section 4.2.2, Appendix H.1 | H1b: criticism of the AfD against other opposition parties |
| `code/ch4_h2/` | Section 4.2.3, Appendices F.4, H.2 | H2: positions and agenda |
| `code/ch4_brandmauer/` | Section 4.3 | the Brandmauer from 2009 to 2026 |
| `code/ch4_reactions/` | Sections 4.2, 4.3, 4.4.3 | applause and interjections |
| `code/ch4_further/` | Section 4.4, Appendix H.3 | East and West, topics, members |
| `code/appendix_did/` | Appendices E, F | difference-in-differences, event study, placebo, timing |
| `code/appendix_bundestag/` | Appendix B | the federal parliament data and results |
| `code/corpus/` | Section 3.2, Appendices A, B | how the corpora were built from the plenary records (documented; needs the raw records) |
| `code/scoring/` | Section 3.3 | how the speeches were scored by the decision model (documented; needs an API key) |
| `spec/` | Section 3.3, Appendix C | the question sets, coalition timelines, AfD entry dates |
| `validation/` | Section 3.4, Appendix D | codebooks and a description of the validation data |
| `config.py` | Section 3.4.2 | paths and the cutoffs every script uses |

## Decision rules

All cutoffs are set once in `config.py`, as chosen in Section 3.4 and listed in Table 10: a speech criticises a party
when one of the six forms of criticism has a probability of at least 0.5; hostile tone at 0.45; personal criticism at
0.55; a clear left-right position at 0.9; a clear position on immigration at 0.7; setting the democratic parties apart
from extremists at 0.5.

## What cannot be rerun from the deposit

Building the corpora needs the plenary records of seventeen parliaments, and scoring needs access to the decision
model. Both steps are documented in `code/corpus/README.md` and `code/scoring/README.md`, with the scripts that build
the corpora and score the speeches. The scored tables in the deposit are their output.

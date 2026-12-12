# Code

One folder per part of the thesis. Each script makes one figure or table, or a small group that shares one computation,
and its docstring names them as the thesis numbers them (for example "Figure 10, Table 14").

## Running

```bash
export THESIS_DATA=/path/to/deposit      # filled by data/get_data.sh
python3 code/build_db.py                 # once: the analysis database, out/analysis.sqlite
python3 code/ch4_h1a/fig10_by_parliament.py
```

Outputs go to `out/figures/` (PDF, named as in the thesis source) and `out/tables/` (plain text with the numbers the
thesis reports).

## Conventions

- Paths and cutoffs come from `config.py` only: `DATA` (the deposit), `DB` (the analysis database), `SPEC`, `OUT`, and
  the `CUT_*` values of Section 3.4. No path to a personal folder, no cutoff typed into a script.
- Figures use `style.py` (`import style as ps`) and are saved with `ps.save(f, name, OUT / "figures")`.
- A script contains what its figure or table needs and nothing else. Code shared by several scripts of a chapter
  lives in one module in that folder (for example `ch4_h1a/common.py`).
- Plain, readable Python: one statement per line, names that say what they hold, comments that explain why.
- Every script runs from the repository root without arguments.

# Data

The data are not part of this repository. They are attached to the release `data-v1` of this repository
(`deposit.tar.gz`, about 50 MB) and downloaded with

```bash
bash data/get_data.sh            # downloads and checks the deposit into data/
```

or set `THESIS_DATA` to a folder that holds the unpacked deposit.

## What the deposit holds

The deposit excludes speech text and speaker names. For state parliaments, `speaker` is based on the
state, party and cleaned speaker name. In six states the records give only a surname (see `SURNAME_ONLY`
in `data/prepare_deposit.py`). Members can share a key, and a change in name or party can split a match.
The same-member comparisons in Table 13 and Figure 31 therefore rely on approximate matches.
Federal speaker numbers use the source speaker identifier.

| Folder | File | Rows | What one row is |
|---|---|---|---|
| `state/` | `speech.csv.gz` | 458,438 | a speech in one of the sixteen state parliaments, 2009 to November 2026, with the decision model's answers about the whole speech |
| `state/` | `pair.csv.gz` | 554,916 | a speech and one party it names, with the answers about how the speaker treats that party |
| `federal/` | `speech.csv.gz` | 113,657 | a speech in the federal parliament, 2009 to 2026 |
| `federal/` | `pair.csv.gz` | 131,346 | a speech in the federal parliament and one party it names |

The two tables of a parliament join on `speech_id`. The main analysis uses speeches of 100 words or more by members of
parliament: `analysis_ok` (state) or `main_sample` with `role == "mp"` (federal), excluding `robust_short_50_99`.
`code/build_db.py` applies these rules and the cutoffs of Section 3.4 and writes the database that Chapter 4 reads.
Of 362,718 eligible state MP speeches, 362,716 have scores. One CDU/CSU and one SPD speech lack scores.
Table 4 counts eligible speeches and Table 12 counts scored speeches. The 92,465 scored federal MP
speeches bring the combined analysis sample to 455,181.

### Columns

Speech facts: `speech_id`, `speaker`, `party`, `state`, `date`, `event_quarter` (quarters since the AfD's first sitting
in that parliament), `word_count`, `role` (`mp` or `government`), `corpus` (`v5_3`: January 2009 to March 2020,
`ext_v8_1`: April 2020 to November 2026).

Answers about the speech (probabilities 0 to 1 unless stated): `policy`, `classifiable` (takes a clear left-right
position), `lr` (left-right position, 0 strong left to 4 strong right), `imm_ok` and `imm` (immigration), `demcamp`
(sets the democratic parties apart from extremists), `govcrit`, `topic` and `topic2`.

Answers about a named party (`target`): the forms of criticism `policy_criticism`, `performance_criticism`,
`integrity_accusation`, `insult`, `ridicule`, `personal_abuse`, and `delegitimisation` (asked, not used); `praise`,
`evaluation`; `tone` (0 to 3) with `tone2` = probability of hostile tone; `sharp` (0 to 2) with `sharp2` = probability of
personal criticism; `valence`.

The question wording is in `spec/questions_*.json`: `v6_10` scored the speeches to March 2020 and the federal
parliament 2013 to 2019, `v6_11` the rest. The wording is the same; `v6_11` adds the BSW as a party that can be named.

## Sources

| Source | Used for | Licence |
|---|---|---|
| State parliament plenary records (PDF), 2009 to 2026 | the state corpus, parsed for this thesis | official records |
| SpeakGer (Lange and Jentsch 2023) | check and fallback for about 2 percent of sittings before 2020 | CC BY 4.0 |
| Open Discourse (Richter et al. 2020) | federal parliament to October 2013 | CC0 |
| CPP-BT (Fobbe 2026, Zenodo 18177196) | federal parliament to January 2026 | CC0 |
| Bundestag open data (XML) and MdB master data | federal parliament from January 2026, members | official records |
| StateParl (Beltermann et al. 2025, GESIS) | checks, sitting lists 2020 to 2023 | GESIS terms of use |

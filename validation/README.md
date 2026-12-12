# Validation data (Section 3.4 and the appendix on the validation)

The validation had three steps, plus a comparison of three decision models inside step 2:

| Step | Speeches | Coded by | Used for |
|---|---|---|---|
| 1 | 20 (46 speech-party pairs) | four authors, blind; ChatGPT, Claude, Gemini | can chat LLMs stand in for human readers? (Figures 7, 35) |
| 2 | 400 | ChatGPT, Claude | Jev's cutoffs (Figure 8, Table 9 Panel A), positions check |
| 2, models | 394 of the 400 (775 pairs) | Jev, Google, Subquadratic, question version v6.9 | choice of the decision model (Table 8, Figure 39) |
| 3 | 80 new speeches, 20 per author | four authors, blind | test at the fixed cutoffs (Table 9 Panel B, Figures 36 to 38, Table 23) |

This folder holds the codebooks the coders used, in German as they were given:
`codebook_step1.md` (step 1), `codebook_step2.md` (step 2: the same codebook with anchor examples for the tone, added
after step 1), `codebook_step3.md` (step 3: the questions the thesis evaluates, with sharpness asked directly).
The anchor examples quote eight short sentences from plenary records.

## Data files

The codes are in the data deposit, folder `validation/` (built by `data/prepare/validation.py` from the working files,
which also hold the speech texts and the coders' key sentences; neither is in the deposit). Authors are `Author A` to
`Author D`; in Figure 35 they are Coder 1 to Coder 4.

`speeches.csv`: `step`, `speech_id`, `state`, `party` (speaker's party), `period` (`before` or `after` the AfD's first
sitting), `words`. State, party and period are empty for step 1, which does not use them.

`step1_codes.csv`, `step2_codes.csv`, `step3_codes.csv`, `jev_answers.csv`, `provider_answers.csv`: one row per answer,
columns `speech_id`, `target` (party asked about; empty for a question on the whole speech), `coder`, `question`,
`value`. A question not asked or left blank has no row.

Questions of the coders (codebook keys):

| Question | Values |
|---|---|
| `evaluation` | 1 if the speech judges the party at all (B2); without it no other answer on the pair counts |
| `praise` | 1 praise (steps 1 and 2) |
| `policy_criticism`, `performance_criticism`, `integrity_accusation`, `insult`, `ridicule`, `personal_abuse` | 1 if the form occurs; criticism = any of the six |
| `delegitimisation` | 1 if the party is denied democratic legitimacy (asked, not part of the measure; steps 1 and 2) |
| `tone` | 0 no criticism, 1 criticism, 2 contempt or integrity accusation, 3 abuse; hostile tone = 2 or 3 |
| `sharpness` | step 3 only: 0 none, 1 substantive, 2 personal criticism |
| `classifiable` | 1 if the speech takes a position on the left-right scale |
| `left_right` | 0 strong left to 4 strong right, only when classifiable (steps 2 and 3) |
| `immigration_classifiable` | 1 if the speech takes a position on immigration |
| `immigration_position` | 0 to 4, only when it does (step 2) |
| `democratic_camp` | 1 if the speech sets the democratic parties apart from extremists (step 3) |
| `topic` | main topic, one of 16 (step 1) |

Questions of the decision models (`jev_answers.csv`: Jev, final question version, on the speeches of all three steps;
`provider_answers.csv`: Jev, Google and Subquadratic, version v6.9, on 394 speeches of step 2):

| Question | Value |
|---|---|
| the six forms, `classifiable`, `immigration_classifiable`, `democratic_camp` | probability of yes |
| `hostile_tone` | probability of tone 2 or 3 |
| `personal_criticism` | probability of sharpness 2 |
| `valence` | score 0 (clearly negative) to 4 (clearly positive) |
| `left_right`, `immigration_position` | score 0 to 4 |
| `topic` | main topic chosen |

Jev answered 399 of the 400 speeches of step 2.

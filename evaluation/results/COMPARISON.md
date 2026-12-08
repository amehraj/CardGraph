# Comparison of the three model runs (2026-12-02)

Same corpus (11 real and 12 authored cards, 4 systems, 24 dated links), same 10 requirements, k = 3,
provider default sampling, empty learned vocabulary and empty graph at the start of each run. Details per run:
`<run>/SUMMARY.md`. The gold standard is kept as it is; precision follows the adjudication policy; gold-item decisions
are per run (448 decisions in `evaluation/adjudication.json`).

## RQ1: transformation

Every card type has gold values (`evaluation/gold/`: real cards one file each; component functions and access roles,
user roles and the references in `structure.json`). The component, user and all-card rows come from the "By group"
table of `<run>/structure.md`; the real-card rows from `<run>/summary.json`. Authored values are matched exactly.

| | Gemini 3.5 flash-lite | Claude Haiku 5.5 | GPT-6 luna |
|---|---|---|---|
| Attribute values, all 23 cards (gold 99): P / R / F1 | 0.86 / 0.73 / 0.79 | 0.71 / 0.95 / 0.81 | 0.83 / 0.92 / 0.87 |
| Values extracted (11 real cards) | 132 | 235 | 218 |
| Precision / recall / F1, attributes, real cards | 0.83 / 0.63 / 0.72 | 0.67 / 0.93 / 0.78 | 0.81 / 0.89 / 0.85 |
| AI model cards (8): P / R | 0.84 / 0.62 | 0.67 / 0.90 | 0.84 / 0.85 |
| Data cards (3): P / R | 0.76 / 0.68 | 0.69 / 1.00 | 0.73 / 1.00 |
| Software component cards (7, functions and access roles, gold 23): P / R | 1.00 / 0.96 | 1.00 / 1.00 | 0.96 / 1.00 |
| Software user cards (5, roles, gold 5): P / R | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| Intended users: P (no card states any, gold 0/11) | 0.00 (4 values) | 0.20 (15) | 0.30 (10) |
| Values in fields the card does not address (gold) | 12 | 51 | 25 |
| Names / organisations | 22/23, 9/11 | 22/23, 9/11 | 22/23, 4/11 |
| Relationships: found of 39 / correct | 37 / 37 | 38 / 38 | 37 / 37 of 38 |
| of which references between cards: found of 11 / correct | 10 / 10 | 10 / 10 | 9 / 9 |

## RQ2: trust measures

| | Gemini | Haiku | GPT-6 luna |
|---|---|---|---|
| C1 schema-valid cards | 23/23 | 23/23 | 23/23 |
| C2 dropped claims, real cards (total) | 18 | 1 | 11 |
| C2 dropped claims, authored cards | 2 | 0 | 0 |
| C3 agreement, authored cards: range (mean) | 0.33-1.00 (0.86) | 0.67-1.00 (0.89) | 0.33-1.00 (0.81) |
| C3 agreement, real cards: range (mean) | 0.09-1.00 (0.65) | 0.18-0.82 (0.50) | 0.09-0.91 (0.55) |
| Wrong values in fields flagged unstable by C3 (real cards) | 12 % (12/103) | 34 % (64/187) | 15 % (27/183) |
| Wrong values in fields not flagged by C3 (real cards) | 38 % (11/29) | 27 % (13/48) | 40 % (14/35) |
| Authored cards: wrong values flagged / not flagged | 0/0, 0/27 | 0/0, 0/28 | 1/3, 0/26 |

For two of three models, wrong values are more frequent where the runs agreed (C3 flags a field only when no two of three runs agree); agreement across runs is not a
reliable signal of correctness, and its relation to errors depends on the model.

## RQ3: compliance analysis

| Check | Expected (cards) | Gemini | Haiku | GPT-6 luna |
|---|---|---|---|---|
| R1, R2, R3, R4, R6, R7, R8, R9, R10 | as expected | all as expected | all as expected | all as expected |
| R5 | not documented | not met (inferred users) | not met (inferred users) | not met (inferred users) |
| **Verdicts as expected** | | **9/10** | **9/10** | **9/10** |
| Translation, 30 texts: exact / same / different / refused | | 8 / 8 / 6 / 8 | 4 / 10 / 13 / 3 | 5 / 10 / 13 / 2 |
| Right decision (exact + same) | | 16/30 | 14/30 | 15/30 |
| Translation model calls | | 147 | 160 | 105 |
| Tightened R2 (also "PII removal form") | met | not met (form not extracted) | met (form extracted) | not met (worded "PII removal process") |
| All checks, seconds, model calls (timed with the 12 checks incl. the two at an earlier date) | | 20 s, 0 | 20 s, 0 | 23 s, 0 |

Checks at an earlier date (R1-early, R6-early; not reported in the paper) are kept in
`compliance/requirements_earlier_dates.json` and evaluated only with `compliance_eval <run> --earlier-dates`
(`compliance_earlier_dates.json`): as expected on Gemini and GPT-6 luna; on Haiku, R1-early returned met because of a
misuse wrongly extracted for Gemini Robotics-ER 2.

Every wrong verdict traces to an extraction error (mostly inferred intended users or a misuse in the wrong field),
not to the rule logic. Most wrong translations use the requirement's own words, which match nothing in the graph.

## Cost and time

| | Gemini | Haiku | GPT-6 luna |
|---|---|---|---|
| Cost | free tier | 0.29 USD | 0.08 USD |
| Load (23 cards, k = 3, from the log file times) | 13 min (rate-limited, 15 requests/min) | 8 min | 12 min |

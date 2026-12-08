# Results: GPT-6 luna (2026-12-02)

Model: `openai/gpt-6-luna` through OpenRouter (rejects `temperature`). Cost: 0.08 USD (test calls, load, translation test).

Common setup (all three runs, 2 Dec 2026): k = 3 runs per extraction, provider default sampling
(`LOCAL_MODEL_SEND_TEMPERATURE=false`), empty learned vocabulary and empty graph at the start, rule-translation prompt
with "structured rule", tool-argument shape check with up to two repairs. Corpus: 23 cards (11 real, 7 components,
5 users), 4 systems with 24 dated links; 10 requirements (two more checked at an earlier date in `compliance_earlier_dates.json`). Gold standard kept as it is (recall against it;
precision by the adjudication policy: a value is correct when the card states it for that field, also when the gold
omits it); gold-item decisions are per run. Comparison of the three runs: `evaluation/results/COMPARISON.md`.

## RQ1: transformation

Every card type has gold values; real cards from `summary.json`, component and user cards and the all-card total from the "By group" table of `structure.md` (authored values matched exactly). GPT-6 luna added "write report" as a function of the Operations Report Writer (exact match counts it wrong; it restates the use of the model; C3 flagged that field) and missed that component's reference to DeepSeek-V4-Pro.

| Scope | Gold | Found | Extracted | Correct | P | R | F1 |
|---|---|---|---|---|---|---|---|
| All real cards (11) | 71 | 63 | 218 | 177 | 0.81 | 0.89 | 0.85 |
| AI model cards (8) | 52 | 44 | 163 | 137 | 0.84 | 0.85 | 0.84 |
| Data cards (3) | 19 | 19 | 55 | 40 | 0.73 | 1.00 | 0.84 |
| Software component cards (7): functions, access roles | 23 | 23 | 24 | 23 | 0.96 | 1.00 | 0.98 |
| Software user cards (5): roles | 5 | 5 | 5 | 5 | 1.00 | 1.00 | 1.00 |
| All cards (23) | 99 | 91 | 247 | 205 | 0.83 | 0.92 | 0.87 |

Errors: section headings of NVIDIA's Model Card++ read as risk factors (Audio2Emotion), catalogue task tags read as intended uses (Gemini Robotics: generation, extraction, recognition), evaluation tasks read as uses (Perch), biases of methods the authors avoided read as dataset biases or risks (FineWeb), inferred intended users (user types P 0.30). 25 values in fields the gold says the card does not address.

Identity and relationships (`structure.md`): names 22/23 (DeepSeek-V4-Pro named after its report title), organisations 4/11 (no organisation extracted for six cards; Segment Anything "Meta AI Research, FAIR", not among the accepted names), relationships 37 of 39 found, 37 of 38 correct (P 0.97, R 0.95); missed: the Operations Report Writer's access to DeepSeek-V4-Pro and the assigned user of Customer 1 (load order).

## RQ2: trust measures

All 23 cards schema-valid (C1). New terms per real card 3 to 60; C2 dropped 0 to 3 claims per real card (11 in total); C3 agreement 0.09 (Llama 3.2) to 0.91, mean 0.55.

| Fields | Fields | Extracted values wrong | Gold items missed |
|---|---|---|---|
| Flagged as unstable by C3 | 35 | 27 of 183 (15 %) | 8 of 62 |
| Not flagged (at least 2 of 3 runs agreed) | 86 | 14 of 35 (40 %) | 0 of 9 |

Wrong values are more frequent in the fields not flagged, as for Gemini.

## RQ3: compliance analysis

- Reference rules (`compliance.json`): 9 of 10 as expected. R5 returned not met: Chronos-2, Perch and Segment Anything violate it through inferred users; Qwen3-0.6B and Llama 3.2 satisfy it through inferred "Developer" values. Reference values reworded to this graph's wording
  (`evaluation/compliance/rule_values/gpt-6-luna.json`): R2 (one value mapped to two: email and IP anonymization), R4, R6, R7, R8 (two values: Llama Guard and Prompt Guard; Code Shield was not extracted), R9, R10.
- Translation of the 30 requirement texts (10 requirements, three wordings, 3 runs each; `translation.json`): 5 exact, 10 same decision, 13 different decision, 2 refused (runs disagreed); 105 model calls; right decision 15 of 30.
  Most different decisions use the requirement's own words, which match nothing in this graph.
- Requirement change (`requirement_change.json`): R2 tightened with "PII removal form": met -> not met (the extracted value is "PII removal process", which the tightened rule does not match); all checks (timed with 12, incl. the two at an earlier date) in 23 s, no model call.
- Inventory (`inventory.md`) and documentation gaps according to the gold (`documentation_gaps.md`, the same for every
  run).

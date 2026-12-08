# Results: Gemini 3.5 flash-lite (2026-12-02)

Model: `gemini-3.5-flash-lite` through Google's OpenAI-compatible endpoint (free tier, 15 requests per minute). Cost: free.

Common setup (all three runs, 2 Dec 2026): k = 3 runs per extraction, provider default sampling
(`LOCAL_MODEL_SEND_TEMPERATURE=false`), empty learned vocabulary and empty graph at the start, rule-translation prompt
with "structured rule", tool-argument shape check with up to two repairs. Corpus: 23 cards (11 real, 7 components,
5 users), 4 systems with 24 dated links; 10 requirements (two more checked at an earlier date in `compliance_earlier_dates.json`). Gold standard kept as it is (recall against it;
precision by the adjudication policy: a value is correct when the card states it for that field, also when the gold
omits it); gold-item decisions are per run. Comparison of the three runs: `evaluation/results/COMPARISON.md`.

## RQ1: transformation

Every card type has gold values; real cards from `summary.json`, component and user cards and the all-card total from the "By group" table of `structure.md` (authored values matched exactly). Gemini missed the Biodiversity Monitor's insert record step: C2 dropped it because its quote ("inserts record step") is not the card's wording.

| Scope | Gold | Found | Extracted | Correct | P | R | F1 |
|---|---|---|---|---|---|---|---|
| All real cards (11) | 71 | 45 | 132 | 109 | 0.83 | 0.63 | 0.72 |
| AI model cards (8) | 52 | 32 | 111 | 93 | 0.84 | 0.62 | 0.71 |
| Data cards (3) | 19 | 13 | 21 | 16 | 0.76 | 0.68 | 0.72 |
| Software component cards (7): functions, access roles | 23 | 22 | 22 | 22 | 1.00 | 0.96 | 0.98 |
| Software user cards (5): roles | 5 | 5 | 5 | 5 | 1.00 | 1.00 | 1.00 |
| All cards (23) | 99 | 72 | 159 | 136 | 0.86 | 0.73 | 0.79 |

Errors: deployment options read as intended uses (Chronos-2), data processing steps read as risk mitigations (FineWeb), evaluation tasks read as intended uses (Perch), inferred intended users (Segment Anything, Qwen3-0.6B, Llama 3.2). No value at all for DeepSeek-V4-Pro (7 gold uses missed). 12 values in fields the gold says the card does not address.

Identity and relationships (`structure.md`): names 22/23 (DeepSeek-V4-Pro named after its report title), organisations 9/11 (FLEURS "pytorch", Qwen3-0.6B none), relationships 37 of 39 found, all correct (P 1.00, R 0.95); the assigned user of Customer 1 is not linked because Support Agent 1 is loaded after it.

## RQ2: trust measures

All 23 cards schema-valid (C1). New terms per real card 0 to 40; C2 dropped 0 to 6 claims per real card (18 in total); C3 agreement 0.09 (Llama 3.2) to 1.0 (DeepSeek-V4-Pro, no values), mean 0.65.

| Fields | Fields | Extracted values wrong | Gold items missed |
|---|---|---|---|
| Flagged as unstable by C3 | 23 | 12 of 103 (12 %) | 12 of 49 |
| Not flagged (at least 2 of 3 runs agreed) | 98 | 11 of 29 (38 %) | 14 of 22 |

Wrong values are more frequent in the fields not flagged: agreement does not point to errors for this model.

## RQ3: compliance analysis

- Reference rules (`compliance.json`): 9 of 10 as expected. R5 (expected not documented) returned not met: Segment Anything violates it through an inferred "Researcher"; Qwen3-0.6B and Llama 3.2 satisfy it through inferred "Developer" values. Reference values reworded to this graph's wording
  (`evaluation/compliance/rule_values/gemini-3.5-flash-lite.json`): R2 mitigation, R3 risk factor, R8 mitigation, R10 misuse.
- Translation of the 30 requirement texts (10 requirements, three wordings, 3 runs each; `translation.json`): 8 exact, 8 same decision, 6 different decision, 8 refused (4: a value not stated in the requirement; 4: runs disagreed); 147 model calls; right decision 16 of 30.
  Most different decisions use the requirement's own words, which match nothing in this graph.
- Requirement change (`requirement_change.json`): R2 tightened with "PII removal form": met -> not met (the form was not extracted, so the change is caused by a missed value); all checks (timed with 12, incl. the two at an earlier date) in 20 s, no model call.
- Inventory (`inventory.md`) and documentation gaps according to the gold (`documentation_gaps.md`, the same for every
  run).

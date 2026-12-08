# Results: Claude Haiku 5.5 (2026-12-02)

Model: `anthropic/claude-haiku-5.5` through OpenRouter (rejects `temperature`). Cost: 0.29 USD (test calls, load, translation test).

Common setup (all three runs, 2 Dec 2026): k = 3 runs per extraction, provider default sampling
(`LOCAL_MODEL_SEND_TEMPERATURE=false`), empty learned vocabulary and empty graph at the start, rule-translation prompt
with "structured rule", tool-argument shape check with up to two repairs. Corpus: 23 cards (11 real, 7 components,
5 users), 4 systems with 24 dated links; 10 requirements, 12 checks. Gold standard kept as it is (recall against it;
precision by the adjudication policy: a value is correct when the card states it for that field, also when the gold
omits it); gold-item decisions are per run. Comparison of the three runs: `evaluation/results/COMPARISON.md`.

## RQ1: transformation

Every card type has gold values; real cards from `summary.json`, component and user cards and the all-card total from the "By group" table of `structure.md` (authored values matched exactly). No error.

| Scope | Gold | Found | Extracted | Correct | P | R | F1 |
|---|---|---|---|---|---|---|---|
| All real cards (11) | 71 | 66 | 235 | 158 | 0.67 | 0.93 | 0.78 |
| AI model cards (8) | 52 | 47 | 181 | 121 | 0.67 | 0.90 | 0.77 |
| Data cards (3) | 19 | 19 | 54 | 37 | 0.69 | 1.00 | 0.81 |
| Software component cards (7): functions, access roles | 23 | 23 | 23 | 23 | 1.00 | 1.00 | 1.00 |
| Software user cards (5): roles | 5 | 5 | 5 | 5 | 1.00 | 1.00 | 1.00 |
| All cards (23) | 99 | 94 | 263 | 186 | 0.71 | 0.95 | 0.81 |

Haiku extracts the most values and finds almost every gold item, but many values are in the wrong field or not stated: safety measures recorded as bias mitigations (Llama 3.2; bias mitigations P 0.12), limitations recorded as bias types (Perch, FLEURS; P 0.33), deployment and usage instructions read as intended uses, intended users inferred from usage or access text (user types P 0.20). 51 values in fields the gold says the card does not address. One of three runs of Qwen3-0.6B's intended-use section failed after two shape repairs and was left out of the vote.

Identity and relationships (`structure.md`): names 22/23 (DeepSeek-V4-Pro named "DeepSeek-V4"), organisations 9/11 (Chronos datasets and FLEURS none), relationships 38 of 39 found, all correct (P 1.00, R 0.97); the assigned user of Customer 1 is not linked (load order).

## RQ2: trust measures

All 23 cards schema-valid (C1). New terms per real card 6 to 62; C2 dropped 1 claim in total; C3 agreement 0.18 (Llama 3.2) to 0.82, mean 0.50.

| Fields | Fields | Extracted values wrong | Gold items missed |
|---|---|---|---|
| Flagged as unstable by C3 | 40 | 64 of 187 (34 %) | 2 of 50 |
| Not flagged (at least 2 of 3 runs agreed) | 81 | 13 of 48 (27 %) | 3 of 21 |

Wrong values are somewhat more frequent in the unstable fields, unlike Gemini and GPT-6 luna.

## RQ3: compliance analysis

- Reference rules (`compliance.json`): 10 of 12 as expected. R1-early (expected not documented) returned met: the Picking Robot Controller satisfies it through a misuse wrongly extracted for Gemini Robotics ER 2. R5 returned not met: Chronos-2, Perch and Gemini Robotics violate it through inferred users; Qwen3-0.6B and Llama 3.2 satisfy it through inferred "Developer" values. Reference values reworded to this graph's wording
  (`evaluation/compliance/rule_values/claude-haiku-5.5.json`): R2 (2 values), R4, R6, R7, R8 (2 values), R9, R10.
- Translation of the 30 requirement texts (10 requirements, three wordings, 3 runs each; `translation.json`): 4 exact, 10 same decision, 13 different decision, 3 refused (2: a value not stated; 1: runs disagreed); 160 model calls; right decision 14 of 30.
  Most different decisions use the requirement's own words, which match nothing in this graph.
- Requirement change (`requirement_change.json`): R2 tightened with "PII removal form": stays met, which is correct for the card (Haiku extracted the "PII removal request form"); all 12 checks in 20 s, no model call.
- Inventory (`inventory.md`) and documentation gaps according to the gold (`documentation_gaps.md`, the same for every
  run).

# Results summary: gemini-3.5-flash-lite (k = 3), 2026-11-30

Status: first run, adjudicated. All 95 unmatched items were decided by the assistant from the card text
(`evaluation/adjudication.json`, each with a reason) and await the owner's check. Gold: the 8 model cards come from
the earlier ODRL study (checked by the owner there); the 2 data-card entries were written by the assistant and are
not yet checked. Precision counts an extracted value as correct when the card states it for that field (also when the
gold omits it); recall is against the gold items.

## Corpus and load

- 23 cards: 8 real AI model cards, 3 real data cards (Chronos datasets, FineWeb, FLEURS), 7 authored software
  components, 5 authored software users; 4 fictional Northwind Retail systems with 24 dated links. FLEURS was added
  after the first scoring (same model, same settings) and is included in all numbers below.
- Load: 22 added, 0 failed. One stalled Gemini request hung the first attempt (fixed: 180 s request timeout).
- Four component references were not linked in the first pass because card names differed in punctuation or a
  parenthetical ("Gemini Robotics-ER 2" vs "Gemini Robotics ER 2", "Audio2Emotion" vs "Audio2Emotion (A2E)", "Perch"
  vs "Perch (google/...)", "FineWeb dataset" vs "fineweb"). Fixed in `cards.resolve_reference` (test added); the five
  affected cards were removed and reloaded. A reference to a card that is loaded later (Customer 1 -> Support Agent 1)
  is also missed; the reload fixed it, the limitation remains.

## Sub-RQ1: extraction against the gold set (model and data cards)

| Scope | Gold items | Found | Extracted | Correct | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| All | 71 | 45 | 109 | 96 | 0.88 | 0.63 | 0.74 |
| AI model cards | 52 | 32 | 91 | 80 | 0.88 | 0.62 | 0.72 |
| Data cards (3) | 19 | 13 | 18 | 16 | 0.89 | 0.68 | 0.77 |
| Intended use types | 38 | 24 | 34 | 34 | 1.00 | 0.63 | 0.77 |
| Intended users | 0 | 0 | 6 | 2 | 0.33 | - | - |
| Risk factors | 6 | 4 | 18 | 13 | 0.72 | 0.67 | 0.69 |
| Risk mitigations | 8 | 3 | 15 | 15 | 1.00 | 0.38 | 0.55 |

- 11 gold items were excluded: the Audio2Emotion corpus file is a summary of the NGC page, and the gold (from the
  full page) contains statements the summary does not (users, bias, privacy measures).
- Main error types: (1) inferred intended users: "Researcher" from requests to cite the paper (Chronos-2, Segment
  Anything) or from "research artifact" (FineWeb), "Developer" from an unrelated sentence (Qwen3); (2) section
  headings read as values: Audio2Emotion's Model Card++ subcard names (bias, explainability, safety, security,
  privacy) became risk factors; (3) safety measures recorded as bias mitigations (Llama 3.2).
- Main misses: DeepSeek-V4-Pro (nothing extracted although it lists 7 uses), Gemini Robotics-ER 2 (5 of 5 gold uses
  missed, 3 other stated uses found), and risk mitigations stated in long sentences.
- Values in fields the gold marks as not addressed: 13 wrong; the other values extracted there are stated in the
  card but were not in the earlier study's structured version.
- Effect on compliance: Qwen3's wrong intended user "Developer" makes Qwen3 satisfy R5 (catalog check of intended
  users); the verdict is correct for the graph but the graph is wrong here, so extraction errors carry into the analysis.

### Identity and relationships (`structure.md`)

| Item | Result |
|---|---|
| Card names (23 cards) | 22/23 correct; DeepSeek-V4-Pro named "DeepSeek-V4" |
| Organisations (11 real cards) | 10/11 correct; FLEURS got "pytorch" (from a link to a fine-tuning script) |
| Relationships (12 authored cards + training data of 8 models) | 36/39 found, 36/37 correct (precision 0.97, recall 0.92) |
| Model / data access, access roles, user roles, assigned user, training data | 25/25 found, no extra |
| Component functions | 11/14 found, 1 extra: Picking Robot Controller lost both functions (paraphrased quotes dropped by C2), Biodiversity Monitor got "classify bird vocalizations" instead of "Use AI Model" |

- These are the numbers after the reference-matching fix. In the first pass 5 of the 11 references between cards
  were missed: 4 because names differed in punctuation or a parenthetical, 1 (Customer 1 -> Support Agent 1) because
  the referenced card was loaded later.
- Training data: only Chronos-2 names a training dataset that has a card in the corpus, and the link was found; the
  other 7 models got no training-data link (correct).

## Sub-RQ2: trust measures

| Card | C1 | New terms | C2 claims | C2 unsupported | C3 |
|---|---|---|---|---|---|
| Chronos-2 | valid | 0 | 7 | 0 | 0.909 |
| Chronos datasets | valid | 0 | 1 | 1 | 0.727 |
| DeepSeek-V4-Pro | valid | 0 | 0 | 0 | 1.000 |
| FineWeb | valid | 9 | 10 | 0 | 0.545 |
| Qwen3-0.6B | valid | 19 | 20 | 1 | 0.545 |
| Llama 3.2 | valid | 4 | 38 | 5 | 0.273 |
| Perch | valid | 8 | 8 | 2 | 0.636 |
| Segment Anything | valid | 4 | 5 | 1 | 0.818 |
| Gemini Robotics-ER 2 | valid | 3 | 6 | 0 | 0.909 |
| Audio2Emotion | valid | 8 | 14 | 1 | 0.545 |

- C1: all 23 cards schema-valid; the informative C1 number is the new vocabulary terms per card (0-19). C2: unsupported quotes are dropped; on the authored Picking Robot Controller all
  function quotes failed (paraphrased "uses ai model"), so the card has no function: C2 trades recall for faithfulness.
- C3 vs errors (after adjudication): in the 22 fields that C3 flagged as unstable, 4 of 73 extracted values are
  wrong (5 %) and 10 of 42 gold items missed; in the 99 unflagged fields, 9 of 36 extracted values are wrong
  (25 %) and 16 of 29 gold items missed. The errors are consistent across runs (the same inferred "Researcher" in
  every run), so C3 does not flag them: agreement measures stability, not correctness.
- Authored component and user cards: C3 0.333-1.0; the shortest cards (users) are all 1.0.

## Sub-RQ3: compliance analysis (11 checks, 9 requirements, 10 distinct provisions)

| ID | Provision | Use case | Mode / date | Verdict | Expected | Translation |
|---|---|---|---|---|---|---|
| R1 | AI Act Art. 5(1)(f), 50(3), Annex III 1(c) | B | systems 2026-07-01 | NOT MET (Call Emotion Analyzer) | NOT MET | exact |
| R1-early | same | C | systems 2026-03-01 | NOT DOCUMENTED | NOT DOCUMENTED* | exact |
| R2 | GDPR Art. 32(1)(a) | E | systems 2026-07-01 | MET (FineWeb) | MET | refused |
| R3 | AI Act Art. 26(2) | B | systems 2026-07-01 | MET (Warehouse Automation) | MET | exact |
| R4 | AI Act Art. 10(2)(f) | B | systems 2026-07-01 | NOT MET (Customer Assistant) | NOT MET | exact |
| R5 | AI Act Art. 13(3)(b) | D / A | catalog | NOT MET (Chronos-2, Segment Anything); 4 not documented | same | refused |
| R6 | AI Act Art. 26(2) | B | systems 2026-07-01 | MET (Customer Assistant) | MET | exact |
| R6-early | same | C | systems 2026-03-01 | NO MATCH | NO MATCH | exact |
| R7 | GDPR Art. 7(1) | G (component to dataset) | systems 2026-07-01 | NOT MET (Customer Chat Service) | NOT MET | refused |
| R8 | AI Act Art. 9(2)(d) | D | catalog | MET (Llama 3.2) | MET | refused |
| R9 | AI Act Art. 10(3) | G (model to training data) | catalog | NOT MET (Chronos-2); 7 not documented | NOT MET | exact |

- Verdicts: 11/11 match. *R1-early's expectation was corrected after the first run: on 2026-03-01 the Customer
  Assistant used Qwen3-0.6B, so the chat component's reference to Llama 3.2 is not valid at that date; the tool
  ignored it and said so in a warning (the authors had missed this). R7-R9 expectations were written before running.
- R9 shows the supply-chain path: Chronos-2 is trained on the Chronos datasets, whose card states evaluation of the
  Chronos models as an intended use (a possible train/test overlap to review); the 7 other models name no training
  data card, so they are not documented.
- Translation (natural language to rule by the model, k = 3 majority): 7/11 exact; the other 4 were refused by the
  guards (no majority of valid rules); none produced a wrong rule. The refused ones contain long multi-word values
  (e.g. "anonymization of email addresses and public IP addresses").
- 10 distinct provisions: AI Act Art. 5(1)(f), 9(2)(d), 10(2)(f), 10(3), 13(3)(b), 26(2), 50(3), Annex III 1(c);
  GDPR Art. 7(1), 32(1)(a). To be checked by the owner (Art. 13(3)(b) and 10(3) are the loosest fits).

### Chat translation with paraphrases (`translation.json`, `translation_summary.json`)

Each of the 9 requirements in its original wording plus 2 author-written paraphrases (informal; question or
instruction), 3 runs each as in the chat, every run recorded; 170 model calls.

| Wording | Exact | Same decision | Different decision | Refused |
|---|---|---|---|---|
| Original (9) | 4 | 2 | 0 | 3 |
| Paraphrase 1, informal (9) | 0 | 1 | 1 | 7 |
| Paraphrase 2, question or instruction (9) | 5 | 0 | 1 | 3 |
| All (27) | 9 | 3 | 2 | 13 |

- Refusals: 11 by the literal-mention guard (the model picked the right graph value, but long extracted values such
  as "presence of personally identifiable information (PII)" are not in the requirement word for word), 2 by
  disagreeing runs.
- Different decisions (shown to the user before evaluation): R1 paraphrase 2 ("Flag every component ...") became
  "must have" instead of "must not have"; R3 paraphrase 1 dropped the robot-risk condition.
- Not stable across sessions: in the earlier run the same day, R1 original was exact and R5 refused; here both were
  "same decision".

## Use cases covered

| Use case | Evidence |
|---|---|
| A. AI inventory | `inventory.md`: what each system used on 2026-03-01 and 2026-07-01, with documented values and quotes |
| B. Policy check | R1, R3, R4, R6 |
| C. Change impact | R1/R1-early, R6/R6-early; unchanged reload (0 requests); 5-card reload |
| D. Model selection | R5, R8 (catalog mode) |
| E. Audit evidence | `inventory.md` (dated use with quotes, 33 link history entries); R2 |
| F. Documentation quality | `documentation_gaps.md`: of 11 fields, the 10 real cards document 1-8 (gold); intended use 10/10, intended users 1/10, misuse 1/10, risk severity 0/10 |
| G. Supply-chain tracing | R7 (component to dataset), R9 (model to training data) |
| H. Internal cards | 7 components, 5 users authored and linked to the real cards |

## Change handling (former Sub-RQ4; folded into Sub-RQ3 and the discussion on 2026-11-30)

- Reloading the unchanged corpus: 22 cards unchanged, 23 links unchanged, 0 model requests, 8 s.
- Changed cards only: removing and reloading 5 cards re-extracted exactly those 5 (about 20 requests); the other 17
  kept their results.
- Requirement change (`requirement_change.json`): R2 tightened (datasets listing PII must also offer a PII removal
  form) and re-checked: MET before, NOT MET after (FineWeb), 0 model calls, no card re-extracted; all 11 checks take
  about 17-19 s against Aura. FineWeb's card does offer a PII removal form, but the extraction missed it, so the
  tightened rule fails on an extraction miss: again, analysis is only as good as the extraction.
- Dated links: R1 and R6 give different verdicts on 2026-03-01 and 2026-07-01 because of the model swap
  (Qwen3-0.6B to Llama 3.2 on 2026-05-01) and the emotion analyzer added on 2026-06-01; audit entries record each link
  change.

## Open before the review

1. Owner check of the two hand-written data-card gold entries (`evaluation/gold/hf_chronos_datasets.json`, `hf_fineweb.json`); the 8 model-card entries were checked in the ODRL study.
2. Owner check of the 95 adjudication decisions in `evaluation/adjudication.json`.
3. Owner check of the article references in `evaluation/compliance/requirements.json`.
4. Second model for the draft: local Qwen 2.5 (qwen2.5:7b-instruct, Ollama), same procedure; it will also record the
   claims C2 drops (`c2_unsupported_items`, added after this run), so the dropped claims can be checked.

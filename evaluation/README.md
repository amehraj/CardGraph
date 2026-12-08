# Evaluation

Scripts and data for evaluating the transformation (RQ1), its trust measures (RQ2), the compliance analysis (RQ3) and
change handling. Every script except the load is read-only on the graph and makes no model calls, unless noted.

## Inputs

| Path | What |
|---|---|
| `../corpus/` | The cards that are loaded: 8 real AI model cards, 3 real data cards, 7 authored components, 5 authored users, 4 systems (`systems/*.json`). Sources in `../corpus/SOURCES.md`. |
| `gold/` | Every card type has gold values. `structure.json`: names, organisations, the values of the software component cards (functions, access roles) and software user cards (roles), and the references between cards (accessed models and data, assigned user, training data). Other files: reference values per real card and field. Model cards: from the hand-typed structured versions of the earlier model-card-to-ODRL study (`build_gold.py`). Data cards: written from the card text. |
| `adjudication.json` | Manual decisions for items the automatic word-overlap match could not decide, each with a reason. |
| `compliance/requirements.json` | The ten compliance requirements of the paper: text, related provision, reference rule, mode and date, expected verdict. `compliance/requirements_earlier_dates.json`: two of them checked at an earlier date (R1-early, R6-early), not reported in the paper. |

## Running one model

Set the model in `.env`, empty the graph, then:

```bash
.venv/bin/python -m cardgraph.load_corpus > evaluation/runs/<run>/load.log      # model calls
.venv/bin/python -m evaluation.export_run <run>                                   # graph -> runs/<run>/cards/*.json
.venv/bin/python -m evaluation.score <run>                                        # extraction.csv, trust.csv, summary.json (incl. wrong values of the real cards in fields C3 flagged / not flagged), review.md
.venv/bin/python -m evaluation.compliance_eval <run> [--translate]                # compliance.json/.csv (--translate: model calls; --earlier-dates: compliance_earlier_dates.json/.csv)
.venv/bin/python -m evaluation.inventory <run>                                    # inventory.md: what each system uses now (use cases A, E)
.venv/bin/python -m evaluation.documentation_gaps <run>                          # documentation_gaps.md (use case F)
.venv/bin/python -m evaluation.score_structure <run>                             # structure.md: names, organisations, relationships, and by group: component values, user values, references, attribute values of all cards (run score first); wrong values of the authored cards in fields C3 flagged / not flagged
.venv/bin/python -m evaluation.requirement_change <run>                          # requirement_change.json (change handling)
.venv/bin/python -m evaluation.translation_eval <run> [--rescore]                # translation.json: chat translation incl. paraphrases (model calls; --rescore: none)
.venv/bin/python -m evaluation.replay_run <run>                                  # rebuild <run>'s graph from its export into an EMPTY Aura (no model calls)
```
Graph-based scripts (compliance_eval, translation_eval, inventory, requirement_change) read the live graph: run them
only for the run whose graph is loaded, or replay that run first. Reference-rule values per run:
`compliance/rule_values/<run>.json`. Gold-item decisions in `adjudication.json` are per run
(`<run>|<card>|<field>|gold:<item>`); value decisions and "excluded" are shared.

`review.md` lists the items still undecided; decide them in `adjudication.json` and rerun `score`.
Results per run are in `results/<run>/`, with a written summary in `results/<run>/SUMMARY.md`.

## Change handling

- Run `load_corpus` again without changes: every card and link is reported unchanged and no model call is made.
- Remove a card (after its system links) and run `load_corpus`: only that card is extracted again.
- Run `compliance_eval <run> --earlier-dates` (`R1-early`, `R6-early`) and compare with `R1`, `R6` to see verdicts follow the dated system links.

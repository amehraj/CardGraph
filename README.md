# metadata-card-knowledge-graph-analysis

CardGraph (package `cardgraph`) turns natural-language cards (AI model, data,
software component, software user) into a Neo4j knowledge
graph and checks compliance questions against it. This file explains how to set it up and run it.

## Example graph

![Graph built from the corpus by the Claude Haiku 5.5 run](evaluation/results/claude-haiku-5.5/graph.svg)

The graph built from the corpus by the Claude Haiku 5.5 run, exported from Neo4j Browser: 267 nodes and 310
relationships (the audit entries are not drawn). Element nodes: AI models (8), data (3), software components (7),
software users (5), software systems (4, the Northwind systems) and organizations (8). Value nodes hold what the cards
document: intended uses, intended users, domains, bias and risk types, risk factors, mitigations, functions and user
roles. Neo4j Browser reuses its colours, so some node types share one: AI models and user roles are both yellow,
intended-user types and bias types both orange. Edge labels name the relationship types (e.g. `HAS_AI_MODEL`,
`TRAINED_ON`, `AI_MODEL_INTENDED_USE_TYPE`).

## Requirements

- Python 3.9 or later
- A Neo4j database: [Neo4j Aura](https://neo4j.com/cloud/aura/) (the free tier works) or a local Neo4j 5
- A language model that supports tool calling, reached in one of these ways:
  - any OpenAI-compatible server: a local [Ollama](https://ollama.com), or a hosted API such as Gemini
  - the Anthropic API

## 1. Clone and install

```
git clone git@github.com:Metadata-Card-Knowledge-Graph-Research/metadata-card-knowledge-graph-analysis.git
cd metadata-card-knowledge-graph-analysis
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run every command below from this folder with the environment active (`source .venv/bin/activate`).

## 2. Create `.env`

```
cp .env.example .env
```

Then fill in `.env`. It is git-ignored; never commit it.

**Neo4j** (from the Aura console, or your local server):
```
NEO4J_URI=neo4j+s://<your-instance>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=<password>
```
Start with an empty database.

**Model.** Pick one of the following, with only one set of these lines active.

Local Ollama (no key):
```
LLM_BACKEND=local
LOCAL_MODEL_BASE_URL=http://localhost:11434/v1
LOCAL_MODEL_NAME=qwen2.5:7b-instruct
LOCAL_MODEL_API_KEY=
```
Pull the model (`ollama pull qwen2.5:7b-instruct`). Start Ollama with a large context window, otherwise long
cards are cut silently:
```
OLLAMA_CONTEXT_LENGTH=32768 ollama serve
```

Gemini (OpenAI-compatible endpoint; a key from [Google AI Studio](https://aistudio.google.com)):
```
LLM_BACKEND=local
LOCAL_MODEL_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LOCAL_MODEL_NAME=gemini-3.5-flash-lite
LOCAL_MODEL_API_KEY=<your key>
LOCAL_MODEL_REQUESTS_PER_MINUTE=15
```
`LOCAL_MODEL_REQUESTS_PER_MINUTE` keeps the application under your key's per-minute limit (15 on a free tier): no
more requests than that are sent in any 60 seconds, and the next one waits. Leave it at `0` for a local server.

Any other OpenAI-compatible server: set `LOCAL_MODEL_BASE_URL`, `LOCAL_MODEL_NAME` and `LOCAL_MODEL_API_KEY`
in the same way. OpenRouter (paid credits), for example Claude Haiku 5.5 or GPT-6 luna:
```
LLM_BACKEND=local
LOCAL_MODEL_BASE_URL=https://openrouter.ai/api/v1
LOCAL_MODEL_NAME=anthropic/claude-haiku-5.5      # or openai/gpt-6-luna
LOCAL_MODEL_API_KEY=<your OpenRouter key>
LOCAL_MODEL_REQUESTS_PER_MINUTE=0
LOCAL_MODEL_SEND_TEMPERATURE=false
```
`LOCAL_MODEL_SEND_TEMPERATURE=false` leaves `temperature` out of the request, for models that reject it (reasoning
models); the provider's default sampling then applies. The default, `true`, sends temperature 0.

Anthropic:
```
LLM_BACKEND=claude
ANTHROPIC_API_KEY=<your key>
CLAUDE_MODEL_SNAPSHOT=<model id>
```

**Runs per card.** `K_RUN_CONSISTENCY=3` extracts every card three times and takes a majority vote. `1` is
three times faster and cheaper, but gives no repeatability measure.

Each name may appear only once in `.env`: when a name appears twice, the last line wins, even an empty one.

## 3. Check the installation

```
python -m pytest tests -q
```
145 tests; this needs no database, model or network.

## 4. Load the cards

```
python -m cardgraph.load_corpus
```
This loads every card in `corpus/` (`corpus/<type>/<card_id>.md` or `.txt`), then the system files in
`corpus/systems/`. It prints one line per card with its checks, and warnings. Running it again is safe:
cards already in the graph are skipped.

To load one card only (system files are then skipped):
```
python -m cardgraph.load_corpus --card hf_chronos_2
```

## 5. Start the interface

```
streamlit run cardgraph/ui/app.py
```
Open http://localhost:8501. The pages are **Cards** (list, add, remove), **Systems** (which system uses which card)
and **Compliance check** (ask a question, confirm the rule, see the verdict). Stop the server with
Ctrl+C. After changing the code, restart it.

Dates are hidden in the interface for now: it shows and checks the links in use now, and a new link starts now
with no end. The graph keeps the validity dates. To show the date controls again (link periods, end/reopen,
change history, checks "as of" a day), start it with `CARDGRAPH_SHOW_DATES=1 streamlit run cardgraph/ui/app.py`.

## 6. Evaluation

`evaluation/` holds the scripts, gold data and results for evaluating the transformation, the trust measures, the
compliance analysis and change handling. How to run it for one model (including the pre-run steps and the rule that
graph-based scripts only run on the graph of the run being evaluated): [evaluation/README.md](evaluation/README.md).

Three model runs (2 Dec 2026; k = 3, provider default sampling, each from an empty graph and vocabulary):
Gemini 3.5 flash-lite (free tier), Claude Haiku 5.5 and GPT-6 luna (OpenRouter). Comparison:
[evaluation/results/COMPARISON.md](evaluation/results/COMPARISON.md); per run: `evaluation/results/<run>/SUMMARY.md`.
All four card types (AI model, data, software component, software user) are scored against gold values.
Exports of every run are in `evaluation/runs/<run>/` (cards, load log, learned vocabulary); a run's graph can be
rebuilt from its export without model calls (`python -m evaluation.replay_run <run>`, into an empty Aura).

To reproduce the results without model calls or API keys: `python -m evaluation.score <run>`, then
`evaluation.score_structure <run>` and `evaluation.documentation_gaps <run>`; these read only the exports and the gold
data. Together they give every number of the extraction tables, including the wrong values in fields that C3 flagged
or did not flag (real cards in `summary.json`, authored cards in `structure.json`). The graph-based results (compliance checks, inventory, requirement change) need a Neo4j database: replay the
run into an empty graph first, then run the scripts listed in [evaluation/README.md](evaluation/README.md).

## Start again from an empty graph

1. In the Aura console (or Neo4j Browser), run `MATCH (n) DETACH DELETE n`.
2. Optional: reset the learned values. In `cardgraph/schemas/learned_vocabularies.json`, set every `"values"` list
   to `[]`.
3. Run `python -m cardgraph.load_corpus` again.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `Connection refused` from the model | Ollama is not running (`ollama serve`) or `LOCAL_MODEL_BASE_URL` is wrong. |
| `401 Unauthorized` / `Authentication Error` | The API key is missing or wrong, or a second, empty `LOCAL_MODEL_API_KEY=` line overrides it. |
| `section failed, nothing was extracted for it (... 429 ...)` | The model's rate limit was hit (set `LOCAL_MODEL_REQUESTS_PER_MINUTE`, or a daily limit was reached). The card is stored without that section; remove it on the Cards page (after removing its system links) and load again later, or use a higher tier. |
| The loader or interface cannot reach Neo4j | Check `NEO4J_URI`, `NEO4J_USERNAME` and `NEO4J_PASSWORD`; an Aura Free instance is deleted after long inactivity. |
| Port 8501 is busy | An old interface is still running (`lsof -i :8501`). |
| `tool arguments do not match the schema after 2 repairs` | The model returned a field in the wrong form (for example a list as text) three times in a row; the section is recorded as failed. Retry the card later or use another model. |
| A model call fails after about 3 minutes (timeout) | The server stalled; each request times out after 180 s and is retried. Repeated timeouts usually mean a daily quota or an overloaded server. |

## License

The code is released under the MIT License (see [LICENSE](LICENSE)). The real model and dataset cards in
`corpus/raw/` and the copies of them in `corpus/<type>/` are third-party texts: they belong to their
publishers and keep their own terms; the MIT License does not apply to them. Their sources are listed in
[corpus/SOURCES.md](corpus/SOURCES.md). The authored Northwind cards and the system files are part of this
project.

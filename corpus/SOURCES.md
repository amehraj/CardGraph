# Corpus sources

Documentation only; no code reads this file.

## Layout

- `raw/`: untouched snapshots of real cards, never loaded directly. To use one, copy it into the layout below.
- `<type>/<card_id>.md|.txt`: what `python -m cardgraph.load_corpus` loads (one file per card; the file name is the card id).
  Types: `ai_model`, `data`, `software_component`, `software_user`. A `.md` file is cleaned
  on load (front matter, HTML, code, tables, links, emphasis removed); a `.txt` file is used as written.

## Real cards in `raw/`

The ten model cards come from an earlier ODRL study
(`../model-card-odrl-converter/evaluation/src/corpus/`, which also holds hand-typed structured
versions of the same ten cards, usable later as extraction gold). "Captured" is when the text was saved.

| File | Source | Captured |
|---|---|---|
| `hf_amazon_chronos-2.md` | https://huggingface.co/amazon/chronos-2 | 2026-10-06 |
| `hf_deepseek-ai_DeepSeek-V4-Pro.md` | https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro | 2026-10-16 |
| `hf_intfloat_multilingual-e5-small.md` | https://huggingface.co/intfloat/multilingual-e5-small | 2026-10-06 |
| `hf_Qwen_Qwen3-0.6B.md` | https://huggingface.co/Qwen/Qwen3-0.6B | 2026-10-06 |
| `hf_Tongyi-MAI_Z-Image-Turbo.md` | https://huggingface.co/Tongyi-MAI/Z-Image-Turbo | 2026-10-06 |
| `kaggle_metaresearch_llama-3.2.md` | https://www.kaggle.com/models/metaresearch/llama-3.2 | 2026-10-29 |
| `kaggle_google_perch.md` | https://www.kaggle.com/models/google/bird-vocalization-classifier | 2026-10-29 (page now describes Perch 2.0) |
| `kaggle_metaresearch_segment-anything.md` | https://www.kaggle.com/models/metaresearch/segment-anything | 2026-10-29 |
| `mg_google_gemini-robotics-er-2.md` | https://console.cloud.google.com/agent-platform/publishers/google/model-garden/gemini-robotics-er-2-preview-info | 2026-10-29 |
| `ngc_nim_nvidia_audio2emotion_model.md` | https://catalog.ngc.nvidia.com/orgs/nim/nvidia/models/audio2emotion_model | 2026-10-16 (a summary written while reading the page, not the raw page text) |
| `hf_autogluon_chronos_datasets.md` | https://huggingface.co/datasets/autogluon/chronos_datasets (dataset card, README.md) | 2026-11-07 |
| `hf_HuggingFaceFW_fineweb.md` | https://huggingface.co/datasets/HuggingFaceFW/fineweb (dataset card, README.md; ODC-By 1.0) | 2026-11-30 |
| `hf_google_fleurs.md` | https://huggingface.co/datasets/google/fleurs (dataset card, README.md; CC-BY 4.0) | 2026-11-30 |

## Loaded set

| Path | What |
|---|---|
| `ai_model/hf_chronos_2.md` | copy of `raw/hf_amazon_chronos-2.md` |
| `data/hf_chronos_datasets.md` | copy of `raw/hf_autogluon_chronos_datasets.md` (the main training data Chronos-2 names) |
| `software_component/demand_forecasting_service.txt` | authored card (fictional Northwind Retail) |
| `software_user/analyst_1.txt` | authored card (fictional Northwind Retail) |
| `ai_model/mg_gemini_robotics_er_2.md` | copy of `raw/mg_google_gemini-robotics-er-2.md` (first added through the interface, then put here so a rebuild keeps it) |
| `ai_model/kaggle_llama_3_2.md` | copy of `raw/kaggle_metaresearch_llama-3.2.md` (added to try a card with intended use, misuse, bias and risk sections) |

`systems/*.json`: the fictional Northwind Retail systems and their dated links to these cards.

"""Build the extraction gold set for the real cards.

Model cards: mapped from the hand-typed structured versions of the same cards made in the earlier
model-card-to-ODRL study (../model-card-odrl-converter/evaluation/src/corpus/<id>.json), field by field
onto this project's card schema. A gold field's text is split into items on ";". An empty gold field
means the card does not address it; any value extracted there counts as invented.

Data cards: written here by hand from the card text (no earlier structured version exists).

The files in evaluation/gold/ are the gold used in the evaluation; they were not revised after seeing the model
output. Rerunning this script needs the earlier study's corpus next to this repository and overwrites them.
Usage: .venv/bin/python -m evaluation.build_gold
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ODRL_CORPUS = HERE.parent.parent / "model-card-odrl-converter" / "evaluation" / "src" / "corpus"

MODEL_CARDS = {
    "hf_chronos_2": "hf-chronos-2",
    "kaggle_llama_3_2": "kaggle-llama-3.2",
    "mg_gemini_robotics_er_2": "mg-gemini-robotics-er-2",
    "hf_qwen3_0_6b": "hf-qwen3-0.6b",
    "hf_deepseek_v4_pro": "hf-deepseek-v4-pro",
    "kaggle_segment_anything": "kaggle-segment-anything",
    "kaggle_perch": "kaggle-perch",
    "ngc_audio2emotion": "ngc-audio2emotion",
}

# Our schema field -> fields of the earlier structured card that carry the same information.
FIELD_MAP = {
    "intended_use.use_types": [("intendedUse", "primaryIntendedUseCases"), ("intendedUse", "secondaryIntendedUseCases")],
    "intended_use.domains": [("intendedUse", "primaryIntendedDomain"), ("intendedUse", "secondaryIntendedDomain")],
    "intended_use.user_types": [("intendedUse", "primaryIntendedUsers"), ("intendedUse", "secondaryIntendedUsers")],
    "misuse.use_types": [("ethicalConsiderations", "misuseCases")],
    "misuse.domains": [("ethicalConsiderations", "prohibitedDomains")],
    "misuse.user_types": [("ethicalConsiderations", "unintendedUsers")],
    "bias.bias_types": [("ethicalConsiderations", "typeOfBias")],
    "bias.mitigation_types": [("ethicalConsiderations", "biasMitigation")],
    "risk.severity": [("ethicalConsiderations", "riskSeverity")],
    "risk.factors": [("ethicalConsiderations", "riskFactors")],
    "risk.mitigation_types": [("ethicalConsiderations", "riskMitigation"), ("ethicalConsiderations", "safetyMeasures"),
                              ("ethicalConsiderations", "securityMeasures")],
}

# Hand-written gold for the two real data cards, from the card text.
DATA_CARDS = {
    "hf_chronos_datasets": {
        "intended_use.use_types": ["training of the Chronos forecasting models",
                                   "evaluation of the Chronos forecasting models"],
    },
    "hf_fleurs": {
        "intended_use.use_types": ["speech recognition (ASR)", "language identification", "retrieval",
                                   "development of speech technology in more languages"],
        "bias.bias_types": ["the benchmark misses many languages"],
        "risk.factors": ["focus on read speech; performance may not carry over to noisy production settings"],
    },
    "hf_fineweb": {
        "intended_use.use_types": ["LLM pretraining", "model training for the machine learning community"],
        "bias.bias_types": ["harmful biases present on the web may be reproduced",
                            "toxic or harmful content remains in the dataset"],
        "bias.mitigation_types": ["URL-level filtering of NSFW and toxic content",
                                  "no machine-learning quality or toxicity classifiers, to avoid removing content in specific dialects"],
        "risk.factors": ["personally identifiable information is likely present",
                         "toxic or harmful content"],
        "risk.mitigation_types": ["anonymization of email addresses", "anonymization of public IP addresses",
                                  "PII removal form"],
    },
}


# Short noun lists (users, domains) are also split on commas; use cases keep their commas.
COMMA_FIELDS = {"intended_use.domains", "intended_use.user_types", "misuse.user_types"}


def _items(text: str, field: str):
    parts = [part.strip().rstrip(".") for part in text.split(";") if part.strip()]
    if field in COMMA_FIELDS:
        parts = [p.strip() for part in parts for p in part.split(",") if p.strip()]
    return parts


def model_gold(card_id: str, source_id: str) -> dict:
    content = json.loads((ODRL_CORPUS / f"{source_id}.json").read_text(encoding="utf-8"))["modelCardContent"]
    fields = {}
    for field, sources in FIELD_MAP.items():
        items = []
        for section, key in sources:
            items += [{"item": item, "source_field": f"{section}.{key}"} for item in _items(content[section].get(key) or "", field)]
        fields[field] = items
    return {"card_id": card_id, "source": f"model-card-odrl-converter corpus/{source_id}.json", "fields": fields}


def data_gold(card_id: str, values: dict) -> dict:
    fields = {field: [{"item": item, "source_field": "hand-written from the card"} for item in values.get(field, [])]
              for field in FIELD_MAP}
    return {"card_id": card_id, "source": "hand-written from the card text", "fields": fields}


def main() -> None:
    out = HERE / "gold"
    out.mkdir(exist_ok=True)
    docs = [model_gold(c, s) for c, s in MODEL_CARDS.items()] + [data_gold(c, v) for c, v in DATA_CARDS.items()]
    for doc in docs:
        doc["status"] = "built by build_gold.py; not revised after seeing the model output"
        (out / f"{doc['card_id']}.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    total = sum(len(v) for d in docs for v in d["fields"].values())
    print(f"wrote {len(docs)} gold cards, {total} gold items, to {out}")


if __name__ == "__main__":
    main()

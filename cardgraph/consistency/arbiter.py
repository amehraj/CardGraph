"""
C3 (determinism): extract an AI model or data card k times (temperature 0) and take a
field-level majority vote. A field where fewer than DISAGREEMENT_THRESHOLD of the runs
agree is flagged. Agreement shows repeatability, not correctness: a model can be
consistently wrong.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Tuple

from ..extraction.extractor import ExtractionResult, extract_card_from_text

DISAGREEMENT_THRESHOLD = 0.6  # fraction of runs that must agree with the most common answer


@dataclass
class AgreementReport:
    node_label: str
    doc_id: str
    k: int
    exact_agreement_rate: float
    field_agreement: Dict[str, float] = field(default_factory=dict)
    flagged_fields: List[str] = field(default_factory=list)


def _field_paths(values: Dict[str, Any]) -> List[str]:
    return [f"{section}.{name}" for section, fields in values.items() for name in fields]


def _get(values: Dict[str, Any], path: str):
    section, name = path.split(".")
    return values.get(section, {}).get(name)


def _comparable(v: Any):
    return frozenset(v) if isinstance(v, list) else v


def run_k_consistency(raw_text: str, node_label: str, doc_id: str, k: int,
                      extract_fn: Callable[..., ExtractionResult] = extract_card_from_text) -> Tuple[ExtractionResult, AgreementReport]:
    runs = [extract_fn(raw_text, node_label, doc_id) for _ in range(k)]
    paths = _field_paths(runs[0].values)
    agreement: Dict[str, float] = {}
    flagged: List[str] = []
    consensus = {s: dict(v) for s, v in runs[0].values.items()}
    for path in paths:
        value, count = Counter(_comparable(_get(r.values, path)) for r in runs).most_common(1)[0]
        agreement[path] = count / k
        if agreement[path] < DISAGREEMENT_THRESHOLD:
            flagged.append(path)
        section, name = path.split(".")
        consensus[section][name] = sorted(value) if isinstance(value, frozenset) else value

    # Each consensus value keeps the quote of the first run that produced it.
    first_claim = {}
    for r in runs:
        for c in r.claims:
            first_claim.setdefault((c.field_path, c.value), c)
    claims = []
    for path in paths:
        value = _get(consensus, path)
        for v in value if isinstance(value, list) else [value]:
            if (path, v) in first_claim:
                claims.append(first_claim[(path, v)])

    rate = sum(1 for a in agreement.values() if a == 1.0) / len(agreement) if agreement else 1.0
    first = runs[0]
    result = ExtractionResult(node_label, doc_id, first.extraction_run_id, first.model_snapshot, first.template_version,
                              consensus, first.provenance, first.unsupported_items, first.failed_sections,
                              first.normalized_doc, claims)
    return result, AgreementReport(node_label, doc_id, k, rate, agreement, flagged)

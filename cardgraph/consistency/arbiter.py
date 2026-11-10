"""
C3 (determinism): extract a card k times (temperature 0) and take a field-level majority
vote. A field where fewer than DISAGREEMENT_THRESHOLD of the runs agree is flagged.
Agreement shows repeatability, not correctness: a model can be consistently wrong.

Fields are "section.name" for AI model and data cards (intended_use.use_types, ...) and
top-level names for component and user cards (functions, accesses, assigned_user, ...).
Each field's result is taken whole from the first run that gave the winning answer: its
values (in that run's order), its claims and its quote spans, so every value written still
has the quote that supports it.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Tuple

from ..extraction.extractor import ExtractionResult, extract_card_from_text
from ..provenance import DOCUMENTED, NOT_DOCUMENTED, FieldProvenance, Span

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
    return [f"{key}.{name}" if isinstance(v, dict) else key for key, v in values.items()
            for name in (v if isinstance(v, dict) else [None])]


def _get(values: Dict[str, Any], path: str):
    key, _, name = path.partition(".")
    return values.get(key, {}).get(name) if name else values.get(key)


def _set(values: Dict[str, Any], path: str, value: Any) -> None:
    key, _, name = path.partition(".")
    if name:
        values[key][name] = value
    else:
        values[key] = value


def _comparable(v: Any):
    """Order-free form for the vote; access items ({reference, element_type}) become tuples."""
    if isinstance(v, list):
        return frozenset(tuple(sorted(x.items())) if isinstance(x, dict) else x for x in v)
    return v


def _field_spans(run: ExtractionResult, path: str) -> List[Span]:
    """The quote spans behind one field of one run: its own provenance when the run records
    provenance per field (component, user), else the spans of its claims for that field."""
    key = path.partition(".")[0]
    if key == path and key in run.provenance:
        return list(run.provenance[key].spans)
    return [Span(run.doc_id, c.start, c.end, c.quote) for c in run.claims if c.field_path == path]


def run_k_consistency(raw_text: str, node_label: str, doc_id: str, k: int,
                      extract_fn: Callable[..., ExtractionResult] = extract_card_from_text) -> Tuple[ExtractionResult, AgreementReport]:
    runs = [extract_fn(raw_text, node_label, doc_id) for _ in range(k)]
    paths = _field_paths(runs[0].values)
    agreement: Dict[str, float] = {}
    flagged: List[str] = []
    consensus = {key: (dict(v) if isinstance(v, dict) else v) for key, v in runs[0].values.items()}
    claims = []
    spans: Dict[str, List[Span]] = {}
    for path in paths:
        votes = [_comparable(_get(r.values, path)) for r in runs]
        winner, count = Counter(votes).most_common(1)[0]
        agreement[path] = count / k
        if agreement[path] < DISAGREEMENT_THRESHOLD:
            flagged.append(path)
        chosen = runs[votes.index(winner)]
        _set(consensus, path, _get(chosen.values, path))
        claims += [c for c in chosen.claims if c.field_path == path]
        spans.setdefault(path.partition(".")[0], []).extend(_field_spans(chosen, path))

    # C2 numbers describe what is written: provenance from the chosen runs, and every value
    # any run dropped for lack of a quote (counted once per field and value).
    provenance = {key: FieldProvenance(key, DOCUMENTED if s else NOT_DOCUMENTED, s) for key, s in spans.items()}
    unsupported = list({(u.field_path, u.claimed_value): u for r in runs for u in r.unsupported_items}.values())

    rate = sum(1 for a in agreement.values() if a == 1.0) / len(agreement) if agreement else 1.0
    first = runs[0]
    result = ExtractionResult(node_label, doc_id, first.extraction_run_id, first.model_snapshot, first.template_version,
                              consensus, provenance, unsupported, first.failed_sections,
                              first.normalized_doc, claims)
    return result, AgreementReport(node_label, doc_id, k, rate, agreement, flagged)

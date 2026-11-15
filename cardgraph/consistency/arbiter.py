"""
C3 (determinism): extract a card k times (temperature 0) and take a field-level majority
vote. A field where fewer than DISAGREEMENT_THRESHOLD of the runs agree is flagged.
Agreement shows repeatability, not correctness: a model can be consistently wrong.

Fields are "section.name" for AI model and data cards (intended_use.use_types, ...) and
top-level names for component and user cards (functions, accesses, assigned_user, ...).
Each field's result is taken whole from the first run that gave the winning answer: its
values (in that run's order), its claims and its quote spans, so every value written still
has the quote that supports it.

A run whose call failed for a section (an AI model or data card section; e.g. a rate limit)
has no answer for that section: it is left out of that section's vote, and the failure is
reported. Agreement is still the share of all k runs that gave the winning answer, so a field
only one run answered scores 1/k and is flagged, never a perfect 1.0. A section that failed
in every run is a failed section of the card. A run whose whole call failed (a component or
user card is one call) is left out of every vote the same way; the card fails only when every
run failed.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Tuple

from ..extraction.extractor import ExtractionCallFailed, ExtractionResult, extract_card_from_text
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
    # (run number, section or "" when the whole call failed, reason) for every failed call
    run_failures: List[Tuple[int, str, str]] = field(default_factory=list)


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
    attempts: List[Any] = []
    for _ in range(k):
        try:
            attempts.append(extract_fn(raw_text, node_label, doc_id))
        except ExtractionCallFailed as exc:  # the whole call failed: this run has no answer at all
            attempts.append(exc)
    run_failures: List[Tuple[int, str, str]] = []
    for i, a in enumerate(attempts, 1):
        if isinstance(a, ExtractionCallFailed):
            run_failures.append((i, "", str(a)))
        else:
            run_failures += [(i, section, reason) for section, reason in a.failed_sections.items()]
    runs = [a for a in attempts if not isinstance(a, ExtractionCallFailed)]
    if not runs:
        raise ExtractionCallFailed("every run failed (" + "; ".join(f"run {i}: {reason}" for i, _, reason in run_failures) + ")")
    failed = [r.failed_sections for r in runs]
    paths = _field_paths(runs[0].values)
    agreement: Dict[str, float] = {}
    flagged: List[str] = []
    consensus = {key: (dict(v) if isinstance(v, dict) else v) for key, v in runs[0].values.items()}
    claims = []
    spans: Dict[str, List[Span]] = {}
    failed_everywhere: Dict[str, str] = {}  # section -> reason (from the first run)
    for path in paths:
        section = path.partition(".")[0]
        answered = [r for r, f in zip(runs, failed) if section not in f]
        if not answered:  # every run failed this section: nothing to vote on, the section is failed
            failed_everywhere.setdefault(section, failed[0][section])
            spans.setdefault(section, [])  # recorded as NOT_DOCUMENTED, as a single failed run is
            continue
        votes = [_comparable(_get(r.values, path)) for r in answered]
        winner, count = Counter(votes).most_common(1)[0]
        agreement[path] = count / k  # a failed run gave no answer, so it does not agree
        if agreement[path] < DISAGREEMENT_THRESHOLD:
            flagged.append(path)
        chosen = answered[votes.index(winner)]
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
                              consensus, provenance, unsupported, failed_everywhere,
                              first.normalized_doc, claims)
    return result, AgreementReport(node_label, doc_id, k, rate, agreement, flagged, run_failures)

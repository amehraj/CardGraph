"""
Extraction of AI model and data cards: one model call per section (intended use,
misuse, bias, risk). Every claimed value must come with a quote that occurs in the
card text (C2); values whose quote cannot be found are dropped and reported as
unsupported, so they never reach the graph. Kept values are matched against the
reference values (vocabulary.match_reference); matching against graph values
happens when the card is written (cards.py).
"""
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from .. import config, vocabulary
from ..provenance import DOCUMENTED, NOT_DOCUMENTED, FieldProvenance, Span, resolve_span
from ..text import NormalizedDocument, normalize_text
from . import prompts
from .llm_client import extract_structured

# A real list field holds a handful of items. A remote model once degenerated into
# a loop returning thousands of near-duplicates for one field; anything this far
# past plausible is a failed call, not content.
MAX_ITEMS_PER_FIELD = 50

_EMPTY_VALUES = {
    "intended_use": {"use_types": [], "domains": [], "user_types": []},
    "misuse": {"use_types": [], "domains": [], "user_types": []},
    "bias": {"bias_types": [], "mitigation_types": []},
    "risk": {"severity": None, "factors": [], "mitigation_types": []},
}


@dataclass
class UnsupportedItem:
    field_path: str
    claimed_value: str
    claimed_quote: str


@dataclass
class Claim:
    """One extracted vocabulary value and the quote that backs it (stored on its graph edge).
    field_path is e.g. "intended_use.use_types", "risk.severity", "functions"."""
    field_path: str
    value: str
    quote: str
    start: int
    end: int


def claims_from(field_path: str, values: List[str], spans: List[Span]) -> List[Claim]:
    return [Claim(field_path, v, sp.quote, sp.start, sp.end) for v, sp in zip(values, spans)]


@dataclass
class ExtractionResult:
    node_label: str
    doc_id: str
    extraction_run_id: str
    model_snapshot: str
    template_version: str
    values: Dict[str, Any]
    provenance: Dict[str, FieldProvenance]
    unsupported_items: List[UnsupportedItem] = field(default_factory=list)
    failed_sections: Dict[str, str] = field(default_factory=dict)  # section -> reason, per section whose call failed
    normalized_doc: NormalizedDocument = None
    claims: List[Claim] = field(default_factory=list)


class ExtractionCallFailed(Exception):
    """The backend gave no usable structured answer (after its own retry). Recorded
    and reported, never silently absorbed."""


def as_item(raw: Any) -> Dict[str, Any]:
    """A claimed item should be a {value, quote} object. A weaker model can flatten it
    to a bare string (seen with llama3.1-8b); treat anything else as empty, so it has no
    quote and is dropped as unsupported instead of crashing the run."""
    return raw if isinstance(raw, dict) else {}


def as_text(value: Any) -> str:
    """A field that should be a string: anything else (a list, a number, null) counts as empty."""
    return value if isinstance(value, str) else ""


def resolve_items(doc: NormalizedDocument, field_path: str, vocab: str, raw_items: List[Any],
                  unsupported: List[UnsupportedItem]) -> Tuple[List[str], List[Span]]:
    """Keep the items whose quote occurs in the card; match their values to the reference values."""
    if len(raw_items) > MAX_ITEMS_PER_FIELD:
        raise ExtractionCallFailed(f"{field_path}: model returned {len(raw_items)} items (> {MAX_ITEMS_PER_FIELD})")
    values: List[str] = []
    spans: List[Span] = []
    for item in _split_items(raw_items):
        quote = as_text(item.get("quote"))
        span = resolve_span(doc.text, quote)
        if span is None or not item["value"].strip():
            unsupported.append(UnsupportedItem(field_path, item["value"], quote))
            continue
        span.source_doc_id = doc.doc_id
        values.append(vocabulary.match_reference(vocab, item["value"])[0])
        spans.append(span)
    return values, spans


def _split_items(raw_items: List[Any]) -> List[Dict[str, Any]]:
    """{value, quote} items with a string value. Asked for one concept per item, a model has
    returned several in one item as a list of strings; each becomes its own item with the
    same quote. Any other non-string value counts as empty (dropped as unsupported)."""
    items = []
    for raw_item in raw_items:
        item = as_item(raw_item)
        value = item.get("value", "")
        parts = [v for v in value if isinstance(v, str)] if isinstance(value, list) else [value if isinstance(value, str) else ""]
        items += [{**item, "value": v} for v in parts]
    return items


def _extract_section(doc: NormalizedDocument, node_label: str, section: str,
                     unsupported: List[UnsupportedItem]) -> Tuple[Dict[str, Any], List[Span], List[Claim]]:
    try:
        raw = extract_structured(prompts.SYSTEM_PROMPT, prompts.build_section_prompt(node_label, section, doc.text),
                                 prompts.section_tool_schema(section))
    except Exception as exc:
        raise ExtractionCallFailed(f"{section}: {exc}") from exc

    values: Dict[str, Any] = {}
    all_spans: List[Span] = []
    claims: List[Claim] = []
    if section == "risk":
        severity = as_item(raw.get("severity", {}))
        severity = {"value": as_text(severity.get("value")), "quote": as_text(severity.get("quote"))}
        quote = severity["quote"]
        span = resolve_span(doc.text, quote) if quote else None
        values["severity"] = None
        if span is not None and severity.get("value", "").strip():
            span.source_doc_id = doc.doc_id
            values["severity"] = vocabulary.match_reference("Severity", severity["value"])[0]
            all_spans.append(span)
            claims.extend(claims_from("risk.severity", [values["severity"]], [span]))
        elif quote:
            unsupported.append(UnsupportedItem("risk.severity", severity.get("value", ""), quote))
    for name in _EMPTY_VALUES[section]:
        if name == "severity":
            continue
        path = f"{section}.{name}"
        vals, spans = resolve_items(doc, path, vocabulary.CARD_FIELDS[node_label][path], raw.get(name, []), unsupported)
        values[name] = vals
        all_spans.extend(spans)
        claims.extend(claims_from(path, vals, spans))
    return values, all_spans, claims


def extract_card_from_text(raw_text: str, node_label: str, doc_id: str) -> ExtractionResult:
    """Every section is sent to the model against the whole card; a section the card
    does not address must come back empty, and the quote check drops any invention."""
    doc = normalize_text(raw_text, doc_id)
    values: Dict[str, Any] = {}
    provenance: Dict[str, FieldProvenance] = {}
    unsupported: List[UnsupportedItem] = []
    failed: Dict[str, str] = {}
    claims: List[Claim] = []
    for section in prompts.SECTIONS:
        try:
            section_values, spans, section_claims = _extract_section(doc, node_label, section, unsupported)
        except ExtractionCallFailed as exc:
            failed[section] = str(exc).removeprefix(f"{section}: ")[:300]  # the cause, visible on the card
            values[section] = {k: (list(v) if isinstance(v, list) else v) for k, v in _EMPTY_VALUES[section].items()}
            provenance[section] = FieldProvenance(section, NOT_DOCUMENTED, [])
            continue
        values[section] = section_values
        claims.extend(section_claims)
        provenance[section] = FieldProvenance(section, DOCUMENTED if spans else NOT_DOCUMENTED, spans)
    return ExtractionResult(node_label, doc_id, str(uuid.uuid4()), config.ACTIVE_MODEL_SNAPSHOT, vocabulary.TEMPLATE_VERSION,
                            values, provenance, unsupported, failed, doc, claims)


def extract_identity(text: str) -> Tuple[Dict[str, str], List[UnsupportedItem]]:
    """The card's own name, its bare core name, and its organisation ("" when not stated),
    and the values dropped because their quote does not occur in the text (C2, as for claims)."""
    result = extract_structured(prompts.SYSTEM_PROMPT, prompts.build_identity_prompt(text), prompts.identity_tool_schema(), tool_name="emit_identity")
    identity: Dict[str, str] = {}
    unsupported: List[UnsupportedItem] = []
    for key in ("element_name", "core_name", "organization_name"):
        item = as_item(result.get(key))
        value, quote = as_text(item.get("value")).strip(), as_text(item.get("quote"))
        if value and resolve_span(text, quote) is None:
            unsupported.append(UnsupportedItem(f"identity.{key}", value, quote))
            value = ""
        identity[key] = value
    return identity, unsupported

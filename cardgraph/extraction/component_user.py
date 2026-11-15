"""
Extraction of software component and software user cards (authored cards), one model
call each. Names of other elements ("the Chronos datasets", "Analyst 2") are extracted
as written; linking them to graph elements happens when the card is written (cards.py).
"""
import uuid
from typing import Dict, List

from .. import config, vocabulary
from ..provenance import DOCUMENTED, NOT_DOCUMENTED, FieldProvenance, resolve_span
from ..text import normalize_text
from . import prompts
from .extractor import (MAX_ITEMS_PER_FIELD, ExtractionCallFailed, ExtractionResult, UnsupportedItem, as_item, as_text,
                        claims_from, resolve_items)
from .llm_client import extract_structured


def _offered(vocab: str, graph_values: Dict[str, List[str]]) -> List[str]:
    """Reference, learned and graph values offered to the model as choices."""
    return sorted(set(vocabulary.reference_values(vocab)) | set(vocabulary.learned_values(vocab)) | set(graph_values.get(vocab, [])))


def _call(prompt: str, schema: dict, what: str) -> dict:
    try:
        return extract_structured(prompts.SYSTEM_PROMPT, prompt, schema)
    except Exception as exc:
        raise ExtractionCallFailed(f"{what} extraction failed: {exc}") from exc


def _result(node_label: str, doc, values, provenance, unsupported, claims) -> ExtractionResult:
    return ExtractionResult(node_label, doc.doc_id, uuid.uuid4().hex, config.ACTIVE_MODEL_SNAPSHOT, vocabulary.TEMPLATE_VERSION,
                            values, provenance, unsupported, {}, doc, claims)


def extract_component_from_text(raw_text: str, doc_id: str, graph_values: Dict[str, List[str]]) -> ExtractionResult:
    doc = normalize_text(raw_text, doc_id)
    unsupported: List[UnsupportedItem] = []
    raw = _call(prompts.build_component_prompt(doc.text),
                prompts.component_tool_schema(_offered("Function_Type", graph_values), _offered("Software_User_Role_Type", graph_values)),
                "Software_Component")

    functions, func_spans = resolve_items(doc, "functions", "Function_Type", raw.get("functions", []), unsupported)
    roles, role_spans = resolve_items(doc, "access_roles", "Software_User_Role_Type", raw.get("access_roles", []), unsupported)

    raw_accesses = raw.get("accesses", [])
    if len(raw_accesses) > MAX_ITEMS_PER_FIELD:
        raise ExtractionCallFailed(f"accesses: model returned {len(raw_accesses)} items (> {MAX_ITEMS_PER_FIELD})")
    accesses, access_spans = [], []
    for raw_access in raw_accesses:
        item = as_item(raw_access)
        quote, reference = as_text(item.get("quote")), as_text(item.get("reference")).strip()
        span = resolve_span(doc.text, quote)
        if span is None or not reference:
            unsupported.append(UnsupportedItem("accesses", reference, quote))
            continue
        span.source_doc_id = doc.doc_id
        accesses.append({"reference": reference, "element_type": as_text(item.get("element_type"))})
        access_spans.append(span)

    provenance = {
        "functions": FieldProvenance("functions", DOCUMENTED if func_spans else NOT_DOCUMENTED, func_spans),
        "access_roles": FieldProvenance("access_roles", DOCUMENTED if role_spans else NOT_DOCUMENTED, role_spans),
        "accesses": FieldProvenance("accesses", DOCUMENTED if access_spans else NOT_DOCUMENTED, access_spans),
    }
    values = {"functions": functions, "access_roles": roles, "accesses": accesses}
    claims = claims_from("functions", functions, func_spans) + claims_from("access_roles", roles, role_spans)
    return _result("Software_Component", doc, values, provenance, unsupported, claims)


def extract_user_from_text(raw_text: str, doc_id: str, graph_values: Dict[str, List[str]]) -> ExtractionResult:
    doc = normalize_text(raw_text, doc_id)
    unsupported: List[UnsupportedItem] = []
    raw = _call(prompts.build_user_prompt(doc.text), prompts.user_tool_schema(_offered("Software_User_Role_Type", graph_values)),
                "Software_User")

    roles, role_spans = resolve_items(doc, "roles", "Software_User_Role_Type", raw.get("roles", []), unsupported)

    # DOCUMENTED needs both a value and a quote that occurs in the card; the local model
    # has returned one without the other, which must not count as a documented fact.
    item = as_item(raw.get("assigned_user", {}))
    quote, value = as_text(item.get("quote")), as_text(item.get("value")).strip() or None
    span = resolve_span(doc.text, quote) if quote else None
    if value and span is None:
        unsupported.append(UnsupportedItem("assigned_user", value, quote))
    if not (value and span):
        value, span = None, None
    else:
        span.source_doc_id = doc.doc_id

    provenance = {
        "roles": FieldProvenance("roles", DOCUMENTED if role_spans else NOT_DOCUMENTED, role_spans),
        "assigned_user": FieldProvenance("assigned_user", DOCUMENTED if span else NOT_DOCUMENTED, [span] if span else []),
    }
    values = {"roles": roles, "assigned_user": value}
    return _result("Software_User", doc, values, provenance, unsupported, claims_from("roles", roles, role_spans))

"""
Cards: add a card, list them, remove one. The interface and the bulk loader
(load_corpus.py) both go through add_card().

A card is one node: its text, extracted claims, name and organisation. It has no
validity of its own; when and where it is used is said by the system links (systems.py).

Adding a card (type, card id, text):
  1. the card id must be new (unique across all card types); a duplicate is refused
     before any model call
  2. the model extracts the card's name and organisation, then its claims; every value
     (name and organisation included) needs a quote found in the text (C2); the claims
     are extracted k times with a majority vote (C3)
  3. values are matched: reference values, then learned values, then new values met earlier
     in the same card, else new (vocabulary.match_known); the graph is not consulted
  4. C1: schema check with closed vocabularies = reference + graph values
  5. references to other cards (TRAINED_ON, ACCESS_*, ASSIGNED_USER) are resolved by name;
     a name that matches no card is reported, never guessed
  6. one transaction writes the card with all its edges; then every value that is neither a
     reference nor a learned value is added to the learned file
"""
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import config, vocabulary
from .consistency.arbiter import AgreementReport, run_k_consistency
from .consistency.metrics import card_metrics
from .consistency.validator import check
from .extraction.component_user import extract_component_from_text, extract_user_from_text
from .extraction.extractor import ExtractionCallFailed, ExtractionResult, extract_card_from_text, extract_identity
from .graph.schema import EDGE_PREFIX, RISK_PROFILE_EDGES
from .graph.store import CardWrite, Edge, GraphStore, StoreError
from .text import normalize_text
from .times import now_iso

TYPE_DIRS = {"ai_model": "AI_Model", "data": "Data", "software_component": "Software_Component", "software_user": "Software_User"}
TYPE_TITLES = {"AI_Model": "AI model", "Data": "Data", "Software_Component": "Software component", "Software_User": "Software user"}
_PREFIX = {label: name for name, label in TYPE_DIRS.items()}
CARD_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_]*$")


class CardError(ValueError):
    """A request that cannot be carried out; the message says why and what to do."""


@dataclass
class AddResult:
    card_id: str
    node_label: str
    element_id: str
    values: Dict[str, Any]
    metrics: Dict[str, Any]
    warnings: List[str] = field(default_factory=list)


def element_id_for(card_id: str, node_label: str) -> str:
    prefix = _PREFIX[node_label]
    return card_id if card_id.startswith(prefix + "_") else f"{prefix}_{card_id}"


# ---- step 3: values already in the graph --------------------------------------

def match_card_values(result: ExtractionResult) -> None:
    """Resolve every value in place (reference, then learned, then the card's own earlier new
    values, else new) and keep the claims in step: two similar new values of one card become one."""
    pool: Dict[str, List[str]] = {}
    renamed: Dict[Tuple[str, str], str] = {}

    def resolve(path: str, vocab: str, value: str) -> str:
        new = vocabulary.match_known(vocab, value, pool.setdefault(vocab, []))
        if new not in pool[vocab]:
            pool[vocab].append(new)
        renamed[(path, value)] = new
        return new

    vocabulary.map_values(result.values, result.node_label, resolve)
    seen = set()
    claims = []
    for c in result.claims:
        c.value = renamed.get((c.field_path, c.value), c.value)
        if (c.field_path, c.value) not in seen:
            seen.add((c.field_path, c.value))
            claims.append(c)
    result.claims = claims


# ---- step 5: references to other cards ---------------------------------------

def distinctive(alias: str) -> bool:
    """Can this alias identify a card inside longer text? Not a plain single word such as
    'datasets' or 'chronos' (a model once gave a dataset card the core name 'datasets', which
    linked every model card mentioning datasets); two or more words, or one word with a digit
    or other non-letter ('chronos-2'), can."""
    words = alias.split()
    return len(words) > 1 or (len(words) == 1 and not words[0].isalpha())


# Words that only say what kind of element a reference names ("the Perch model", "the FineWeb dataset").
_GENERIC_WORDS = {"the", "a", "an", "model", "dataset", "data"}


def _name_form(text: str) -> str:
    """A name for comparison: lower case, a parenthetical removed ("Audio2Emotion (A2E)"), punctuation as
    spaces ("Robotics-ER" and "Robotics ER" are the same name)."""
    text = re.sub(r"\([^)]*\)", " ", text.lower())
    return " ".join(re.sub(r"[^a-z0-9.]+", " ", text).split())


def _core(text: str) -> str:
    return " ".join(w for w in _name_form(text).split() if w not in _GENERIC_WORDS)


def resolve_reference(reference: str, node_label: str, index: Dict[str, Dict[str, Any]], exclude: str = "") -> Optional[Dict[str, Any]]:
    """The card of this type that `reference` names: an exact alias first (ignoring case, punctuation,
    a parenthetical and generic words such as "model"), then a distinctive alias contained in the
    reference or the other way round. None if no card matches."""
    ref, ref_core = _name_form(reference), _core(reference)
    candidates = [(card_id, c) for card_id, c in sorted(index.items()) if c["label"] == node_label and card_id != exclude]
    for card_id, c in candidates:
        if ref_core and (ref_core in {_core(a) for a in c["aliases"]} or ref == _name_form(card_id)):
            return c
    for _card_id, c in candidates:
        for alias in c["aliases"]:
            a = _name_form(alias)
            if a and distinctive(a) and (a in ref or ref in a):
                return c
    return None


def training_data(text: str, index: Dict[str, Dict[str, Any]]) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[int, int]], List[str]]:
    """(data card, (start, end) of its name in the text, matching element ids): the one data card
    whose name (a distinctive alias) occurs in an AI model card's text."""
    lowered = text.lower()
    hits: Dict[str, Tuple[Dict[str, Any], Tuple[int, int]]] = {}
    for c in index.values():
        if c["label"] != "Data":
            continue
        for alias in c["aliases"]:
            at = lowered.find(alias.lower()) if distinctive(alias) else -1
            if at != -1 and c["element_id"] not in hits:
                hits[c["element_id"]] = (c, (at, at + len(alias)))
    if len(hits) == 1:
        card, span = next(iter(hits.values()))
        return card, span, list(hits)
    return None, None, sorted(hits)


def _quote_props(quote: Optional[str], start: Optional[int] = None, end: Optional[int] = None) -> Dict[str, Any]:
    return {"quote": quote, "span_start": start, "span_end": end} if quote else {}


def _reference(rel: str, card: Dict[str, Any], text: str, start: int, end: int, run_props: Dict[str, Any]) -> Edge:
    return Edge(rel, card["label"], card["element_id"], {**run_props, **_quote_props(text[start:end], start, end)}, to_element=True)


def build_edges(result: ExtractionResult, index: Dict[str, Dict[str, Any]], card_id: str, run_props: Dict[str, Any]
                ) -> Tuple[List[Edge], List[str]]:
    """The card's claim and reference edges, and warnings for names that matched no card."""
    label, values = result.node_label, result.values
    text = result.normalized_doc.text
    claims = {(c.field_path, c.value): c for c in result.claims}
    edges: List[Edge] = []
    warnings: List[str] = []

    def claim_props(path: str, value: str) -> Dict[str, Any]:
        c = claims.get((path, value))
        return {**run_props, **(_quote_props(c.quote, c.start, c.end) if c else {})}

    if label in EDGE_PREFIX:
        for path, _vocab, value in vocabulary.vocab_items(values, label):
            suffix, target = RISK_PROFILE_EDGES[path]
            edges.append(Edge(f"{EDGE_PREFIX[label]}_{suffix}", target, value, claim_props(path, value)))
        if label == "AI_Model":
            data, span, hits = training_data(text, index)
            if data:
                edges.append(_reference("TRAINED_ON", data, text, span[0], span[1], run_props))
            elif hits:
                warnings.append(f"training data is ambiguous ({', '.join(hits)} all named); no TRAINED_ON link")
            else:
                warnings.append("no data card in the graph is named in this card; no TRAINED_ON link "
                                "(add the data card first, then remove and re-add this card)")
    elif label == "Software_Component":
        edges += [Edge("HAS_FUNCTION", "Function_Type", v, claim_props("functions", v)) for v in values["functions"]]
        edges += [Edge("HAS_ACCESS", "Software_User_Role_Type", v, claim_props("access_roles", v), incoming=True)
                  for v in values["access_roles"]]
        for access, span in zip(values["accesses"], result.provenance["accesses"].spans):
            target = resolve_reference(access["reference"], access["element_type"], index, exclude=card_id)
            if target is None:
                warnings.append(f"'{access['reference']}' matches no {access['element_type']} card in the graph; no link")
                continue
            rel = "ACCESS_DATA" if access["element_type"] == "Data" else "ACCESS_AI_MODEL"
            edges.append(_reference(rel, target, text, span.start, span.end, run_props))
    else:
        edges += [Edge("SOFTWARE_USER_ROLE_TYPE_OF", "Software_User_Role_Type", v, claim_props("roles", v)) for v in values["roles"]]
        if values.get("assigned_user"):
            target = resolve_reference(values["assigned_user"], "Software_User", index, exclude=card_id)
            span = result.provenance["assigned_user"].spans[0]
            if target is None:
                warnings.append(f"assigned user '{values['assigned_user']}' matches no user card in the graph; no link")
            else:
                edges.append(_reference("ASSIGNED_USER", target, text, span.start, span.end, run_props))
    return edges, warnings


# ---- the operations ----------------------------------------------------------

def _extract(node_label: str, text: str, doc_id: str, graph_values: Dict[str, List[str]], k: int
             ) -> Tuple[ExtractionResult, Optional[AgreementReport]]:
    if node_label in EDGE_PREFIX:
        extract = extract_card_from_text
    else:
        authored = extract_component_from_text if node_label == "Software_Component" else extract_user_from_text
        extract = lambda t, _label, d: authored(t, d, graph_values)  # noqa: E731
    if k > 1:
        return run_k_consistency(text, node_label, doc_id, k, extract_fn=extract)
    return extract(text, node_label, doc_id), None


def add_card(store: GraphStore, node_label: str, card_id: str, text: str, source: str = "interface",
             k: Optional[int] = None, now: Optional[str] = None, log: Callable[[str], None] = lambda _: None) -> AddResult:
    """Add a new card; refused when a card with the same id already exists."""
    if node_label not in TYPE_TITLES:
        raise CardError(f"unknown card type {node_label!r}")
    card_id = card_id.strip()
    if not CARD_ID_PATTERN.match(card_id):
        raise CardError(f"card id {card_id!r}: use lowercase letters, digits and underscores, starting with a letter or digit")
    if not text.strip():
        raise CardError("the card text is empty")
    index = store.card_index()
    if card_id in index:
        raise CardError(f"a card with id {card_id!r} already exists ({TYPE_TITLES[index[card_id]['label']]}); nothing was added")

    k = config.K_RUN_CONSISTENCY if k is None else k
    vocabulary.reload_learned()
    doc = normalize_text(text, card_id)
    graph_values = store.vocab_values()
    log(f"{card_id}: extracting name and organisation")
    try:
        identity, identity_unsupported = extract_identity(doc.text)
        log(f"{card_id}: extracting claims" + (f" ({k} runs)" if k > 1 else ""))
        result, agreement = _extract(node_label, doc.text, doc.doc_id, graph_values, k)
    except ExtractionCallFailed as exc:
        raise CardError(f"extraction failed, nothing was written: {exc}") from exc
    except Exception as exc:  # backend unreachable, timeout, ...
        raise CardError(f"the model call failed, nothing was written: {exc}") from exc

    result.unsupported_items += identity_unsupported
    match_card_values(result)
    metrics = card_metrics(result, check(result.values, node_label, graph_values), agreement)
    run_props = {"extraction_run_id": result.extraction_run_id, "model_snapshot": result.model_snapshot,
                 "template_version": result.template_version, "source_doc_id": doc.doc_id}
    edges, warnings = build_edges(result, index, card_id, run_props)
    organization = identity["organization_name"] or None
    if node_label in ("AI_Model", "Data") and not organization:
        warnings.append("the card states no organisation; no owner/developer link")
    warnings += [f"section failed, nothing was extracted for it ({section}: {reason})"
                 for section, reason in result.failed_sections.items()]
    warnings += [f"run {i} failed{' for ' + section if section else ''} and was left out of the vote ({reason})"
                 for i, section, reason in (agreement.run_failures if agreement else [])
                 if section not in result.failed_sections]
    name = identity["element_name"] or card_id.replace("_", " ")
    aliases = sorted({card_id.replace("_", " "), name.lower(), identity["core_name"].lower()} - {""})
    element_id = element_id_for(card_id, node_label)
    try:
        store.write_card(CardWrite(
            node_label=node_label, element_id=element_id, card_id=card_id, added_at=now or now_iso(), name=name,
            aliases=aliases, organization=organization, content_hash=doc.content_hash, raw_text=doc.text, source=source,
            props={**metrics, **{k_: v for k_, v in run_props.items() if k_ != "source_doc_id"}}, edges=edges))
    except StoreError as exc:  # e.g. the same id added meanwhile
        raise CardError(f"{exc}; nothing was added") from exc
    learned: Dict[str, List[str]] = {}
    for _path, vocab, value in vocabulary.vocab_items(result.values, node_label):
        learned.setdefault(vocab, []).append(value)
    vocabulary.add_learned(learned)
    return AddResult(card_id, node_label, element_id, result.values, metrics, warnings)


def delete_card(store: GraphStore, card_id: str, now: Optional[str] = None) -> None:
    """Remove a card; refused while a system links to it."""
    if card_id not in store.card_index():
        raise CardError(f"no card {card_id!r}")
    try:
        store.delete_card(card_id, now or now_iso())
    except StoreError as exc:
        raise CardError(str(exc)) from exc

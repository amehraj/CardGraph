"""
Cards: add a card or a new version of it, change its validity, list them. The
interface and the bulk loader (load_corpus.py) both go through add_version().

Adding a version (type, card id, version label, text):
  1. the label must be new for that card (labels are free text: "3.5", "2024", "v1");
     order is the time a version is added, never the label
  2. the model extracts the card's name and organisation, then its claims; every claim
     needs a quote found in the text (C2); AI model and data cards are extracted k
     times with a majority vote (C3)
  3. values are matched: reference values, then values already in the graph, else new
     (vocabulary.match_known)
  4. C1: schema check with closed vocabularies = reference + graph values
  5. links to other cards already in the graph (TRAINED_ON, ACCESS_*, ASSIGNED_USER)
     are resolved by name; a name that matches no card is reported, never guessed
  6. one transaction writes the version (valid from now, open end) and ends the
     previous latest version at the same moment
Nothing is extracted or written when a check in step 1 fails.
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
from .graph.store import Edge, GraphStore, VersionWrite
from .text import normalize_text
from .times import now_iso, parse_dt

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
    version_label: str
    version_id: str
    values: Dict[str, Any]
    metrics: Dict[str, Any]
    warnings: List[str] = field(default_factory=list)


def element_id_for(card_id: str, node_label: str) -> str:
    prefix = _PREFIX[node_label]
    return card_id if card_id.startswith(prefix + "_") else f"{prefix}_{card_id}"


# ---- step 3: values already in the graph --------------------------------------

def match_graph_values(result: ExtractionResult, graph_values: Dict[str, List[str]]) -> None:
    """Resolve every value in place (reference, then graph, else new) and keep the claims
    in step. A new value joins the pool, so two similar new values of one card become one."""
    pool = {vocab: list(values) for vocab, values in graph_values.items()}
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


# ---- step 5: links to other cards --------------------------------------------

def resolve_reference(reference: str, node_label: str, index: Dict[str, Dict[str, Any]], exclude: str = "") -> Optional[str]:
    """Element id of the card of this type that `reference` names: an exact alias first,
    then an alias contained in the reference or the other way round. None if no card matches."""
    ref = reference.strip().lower()
    candidates = [(card_id, c) for card_id, c in sorted(index.items()) if c["label"] == node_label and card_id != exclude]
    for card_id, c in candidates:
        if ref in [a.lower() for a in c["aliases"]] or ref == card_id:
            return c["element_id"]
    for _card_id, c in candidates:
        if any(a and (a.lower() in ref or ref in a.lower()) for a in c["aliases"]):
            return c["element_id"]
    return None


def training_data(text: str, index: Dict[str, Dict[str, Any]]) -> Tuple[Optional[str], Optional[str], List[str]]:
    """(data element id, the alias as written in the text, matching ids): the one data card
    whose name (alias longer than 3 characters) occurs in an AI model card's text."""
    lowered = text.lower()
    hits: Dict[str, str] = {}
    for c in index.values():
        if c["label"] != "Data":
            continue
        for alias in c["aliases"]:
            at = lowered.find(alias.lower()) if len(alias) > 3 else -1
            if at != -1:
                hits.setdefault(c["element_id"], text[at:at + len(alias)])
    if len(hits) == 1:
        element_id, quote = next(iter(hits.items()))
        return element_id, quote, list(hits)
    return None, None, sorted(hits)


def _quote_props(quote: Optional[str], start: Optional[int] = None, end: Optional[int] = None) -> Dict[str, Any]:
    return {"quote": quote, "span_start": start, "span_end": end} if quote else {}


def build_edges(result: ExtractionResult, index: Dict[str, Dict[str, Any]], card_id: str, run_props: Dict[str, Any]
                ) -> Tuple[List[Edge], List[str]]:
    """The version's claim and link edges, and warnings for names that matched no card."""
    label, values = result.node_label, result.values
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
            data_id, quote, hits = training_data(result.normalized_doc.text, index)
            if data_id:
                edges.append(Edge("TRAINED_ON", "Data", data_id, {**run_props, **_quote_props(quote)}, to_element=True))
            elif hits:
                warnings.append(f"training data is ambiguous ({', '.join(hits)} all named); no TRAINED_ON link")
            else:
                warnings.append("no data card in the graph is named in this card; no TRAINED_ON link "
                                "(add the data card, then add a new version of this card)")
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
            edges.append(Edge(rel, access["element_type"], target, {**run_props, **_quote_props(span.quote, span.start, span.end)}, to_element=True))
    else:
        edges += [Edge("SOFTWARE_USER_ROLE_TYPE_OF", "Software_User_Role_Type", v, claim_props("roles", v)) for v in values["roles"]]
        if values.get("assigned_user"):
            target = resolve_reference(values["assigned_user"], "Software_User", index, exclude=card_id)
            span = result.provenance["assigned_user"].spans[0]
            if target is None:
                warnings.append(f"assigned user '{values['assigned_user']}' matches no user card in the graph; no link")
            else:
                edges.append(Edge("ASSIGNED_USER", "Software_User", target, {**run_props, **_quote_props(span.quote, span.start, span.end)}, to_element=True))
    return edges, warnings


# ---- the operations ----------------------------------------------------------

def _extract(node_label: str, text: str, doc_id: str, graph_values: Dict[str, List[str]], k: int
             ) -> Tuple[ExtractionResult, Optional[AgreementReport]]:
    if node_label in EDGE_PREFIX:
        if k > 1:
            return run_k_consistency(text, node_label, doc_id, k)
        return extract_card_from_text(text, node_label, doc_id), None
    extract = extract_component_from_text if node_label == "Software_Component" else extract_user_from_text
    return extract(text, doc_id, graph_values), None


def add_version(store: GraphStore, node_label: str, card_id: str, version_label: str, text: str,
                source: str = "interface", k: Optional[int] = None, now: Optional[str] = None,
                log: Callable[[str], None] = lambda _: None) -> AddResult:
    """Add a card (its first version) or a new version of an existing card."""
    if node_label not in TYPE_TITLES:
        raise CardError(f"unknown card type {node_label!r}")
    card_id, version_label = card_id.strip(), version_label.strip()
    if not CARD_ID_PATTERN.match(card_id):
        raise CardError(f"card id {card_id!r}: use lowercase letters, digits and underscores, starting with a letter or digit")
    if not version_label:
        raise CardError("a version label is required (for example 1, 3.7 or 2026)")
    if not text.strip():
        raise CardError("the card text is empty")
    index = store.card_index()
    existing = index.get(card_id)
    if existing and existing["label"] != node_label:
        raise CardError(f"{card_id!r} is already a card of type {TYPE_TITLES[existing['label']]}")
    element_id = existing["element_id"] if existing else element_id_for(card_id, node_label)
    versions = store.versions(element_id) if existing else []
    if any(v["label"] == version_label for v in versions):
        raise CardError(f"{card_id!r} already has a version {version_label!r}; use a new label")

    k = config.K_RUN_CONSISTENCY if k is None else k
    doc = normalize_text(text, f"{card_id}@{version_label}")
    graph_values = store.vocab_values()
    log(f"{card_id}@{version_label}: extracting name and organisation")
    try:
        identity = extract_identity(doc.text)
        log(f"{card_id}@{version_label}: extracting claims" + (f" ({k} runs)" if node_label in EDGE_PREFIX and k > 1 else ""))
        result, agreement = _extract(node_label, doc.text, doc.doc_id, graph_values, k)
    except ExtractionCallFailed as exc:
        raise CardError(f"extraction failed, nothing was written: {exc}") from exc
    except Exception as exc:  # backend unreachable, timeout, ...
        raise CardError(f"the model call failed, nothing was written: {exc}") from exc

    match_graph_values(result, graph_values)
    metrics = card_metrics(result, check(result.values, node_label, graph_values), agreement)
    run_props = {"extraction_run_id": result.extraction_run_id, "model_snapshot": result.model_snapshot,
                 "template_version": result.template_version, "source_doc_id": doc.doc_id}
    edges, warnings = build_edges(result, index, card_id, run_props)
    organization = identity["organization_name"] or None
    if node_label in ("AI_Model", "Data") and not organization:
        warnings.append("the card states no organisation; no owner/developer link")
    name = identity["element_name"] or card_id.replace("_", " ")
    aliases = {card_id.replace("_", " "), name.lower(), identity["core_name"].lower()} - {""}
    if existing:
        aliases |= {a.lower() for a in existing["aliases"]}

    store.write_version(VersionWrite(
        node_label=node_label, element_id=element_id, card_id=card_id, name=name, aliases=sorted(aliases),
        organization=organization, version_label=version_label, valid_from=now or now_iso(),
        content_hash=doc.content_hash, raw_text=doc.text, source=source,
        props={**metrics, **{k_: v for k_, v in run_props.items() if k_ != "source_doc_id"}},
        close_version_id=versions[-1]["version_id"] if versions else None, edges=edges))
    return AddResult(card_id, node_label, version_label, f"{element_id}@{version_label}", result.values, metrics, warnings)


def set_valid_to(store: GraphStore, card_id: str, valid_to: Optional[str]) -> str:
    """Set (ISO time) or clear (None) the end of the card's latest version. Returns its version id."""
    card = store.card_index().get(card_id)
    if not card:
        raise CardError(f"no card {card_id!r} in the graph")
    latest = store.versions(card["element_id"])[-1]
    if valid_to is not None and parse_dt(valid_to) <= parse_dt(latest["valid_from"]):
        raise CardError(f"the end must be after the version's start ({latest['valid_from']})")
    store.set_valid_to(latest["version_id"], valid_to)
    return latest["version_id"]


def status(valid_from: str, valid_to: Optional[str], now: Optional[str] = None) -> str:
    """'valid', 'ended' or 'valid until <time>' at `now`."""
    at = parse_dt(now or now_iso())
    if parse_dt(valid_from) > at:
        return "not yet valid"
    if valid_to is None:
        return "valid"
    return "ended" if parse_dt(valid_to) <= at else f"valid until {valid_to}"

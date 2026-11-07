"""In-memory stand-ins for the graph store and the model-backed extractors (no Neo4j, no model)."""
import copy

from cardgraph import cards
from cardgraph.extraction.extractor import Claim, ExtractionResult
from cardgraph.provenance import FieldProvenance, Span
from cardgraph.text import normalize_text
from cardgraph.times import parse_dt


class FakeStore:
    """Keeps what GraphStore would write; reads answer from it."""

    def __init__(self, vocab=None):
        self.cards = {}       # card_id -> {label, element_id, name, aliases}
        self.version_rows = {}  # element_id -> [version dict], oldest first
        self.edges = {}       # version_id -> [Edge]
        self.vocab = copy.deepcopy(vocab or {})
        self.writes = []

    def card_index(self):
        return copy.deepcopy(self.cards)

    def versions(self, element_id):
        return copy.deepcopy(self.version_rows.get(element_id, []))

    def vocab_values(self):
        return copy.deepcopy(self.vocab)

    def write_version(self, w):
        self.writes.append(w)
        self.cards[w.card_id] = {"label": w.node_label, "card_id": w.card_id, "element_id": w.element_id, "name": w.name, "aliases": w.aliases}
        rows = self.version_rows.setdefault(w.element_id, [])
        if w.close_version_id:
            prev = next(v for v in rows if v["version_id"] == w.close_version_id)
            if prev["valid_to"] is None or parse_dt(prev["valid_to"]) > parse_dt(w.valid_from):
                prev["valid_to"] = w.valid_from
        vid = f"{w.element_id}@{w.version_label}"
        rows.append({"version_id": vid, "label": w.version_label, "valid_from": w.valid_from, "valid_to": None,
                     "content_hash": w.content_hash, "source": w.source, **w.props})
        self.edges[vid] = w.edges
        for e in w.edges:
            if not e.to_element:
                values = self.vocab.setdefault(e.target_label, [])
                if e.target_key not in values:
                    values.append(e.target_key)

    def ensure_schema(self):
        pass

    def list_cards(self):
        rows = []
        for card_id, c in sorted(self.cards.items()):
            vs = self.version_rows[c["element_id"]]
            latest = vs[-1]
            rows.append({"type": c["label"], "card_id": card_id, "element_id": c["element_id"], "name": c["name"],
                         "versions": len(vs), "version": latest["label"], "version_id": latest["version_id"],
                         "valid_from": latest["valid_from"], "valid_to": latest["valid_to"], "c1_valid": latest.get("c1_valid"),
                         "c2_claims": latest.get("c2_claims"), "c2_unsupported": latest.get("c2_unsupported"),
                         "c3_agreement": latest.get("c3_agreement")})
        return rows

    def set_valid_to(self, version_id, valid_to):
        for rows in self.version_rows.values():
            for v in rows:
                if v["version_id"] == version_id:
                    v["valid_to"] = valid_to


EMPTY = {"intended_use": {"use_types": [], "domains": [], "user_types": []},
         "misuse": {"use_types": [], "domains": [], "user_types": []},
         "bias": {"bias_types": [], "mitigation_types": []},
         "risk": {"severity": None, "factors": [], "mitigation_types": []}}


def quoted(text, field_path, value, quote):
    start = text.index(quote)
    return Claim(field_path, value, quote, start, start + len(quote))


def stub_models(monkeypatch, identity=None, card=None, component=None, user=None):
    """Replace every model call. card(text, label, doc_id) -> (values, claims)."""
    monkeypatch.setattr(cards, "extract_identity", lambda text: {"element_name": "", "core_name": "", "organization_name": "", **(identity or {})})

    def fake_card(text, label, doc_id):
        values, claims = card(text, label, doc_id) if card else (copy.deepcopy(EMPTY), [])
        doc = normalize_text(text, doc_id)
        return ExtractionResult(label, doc_id, "run-1", "test-model", "v1", values,
                                {s: FieldProvenance(s, "DOCUMENTED" if values[s] else "NOT_DOCUMENTED") for s in values}, normalized_doc=doc, claims=claims)

    def fake_k(text, label, doc_id, k):
        return fake_card(text, label, doc_id), None

    monkeypatch.setattr(cards, "extract_card_from_text", fake_card)
    monkeypatch.setattr(cards, "run_k_consistency", fake_k)

    def fake_component(text, doc_id, graph_values):
        doc = normalize_text(text, doc_id)
        values, spans = component(text) if component else ({"functions": [], "access_roles": [], "accesses": []}, [])
        prov = {"accesses": FieldProvenance("accesses", "DOCUMENTED", [Span(doc_id, doc.text.index(q), doc.text.index(q) + len(q), q) for q in spans])}
        return ExtractionResult("Software_Component", doc_id, "run-1", "test-model", "v1", values, prov, normalized_doc=doc,
                                claims=[quoted(doc.text, "functions", f, f.lower()) for f in values["functions"] if f.lower() in doc.text])

    def fake_user(text, doc_id, graph_values):
        doc = normalize_text(text, doc_id)
        values, quote = user(text) if user else ({"roles": [], "assigned_user": None}, None)
        spans = [Span(doc_id, doc.text.index(quote), doc.text.index(quote) + len(quote), quote)] if quote else []
        return ExtractionResult("Software_User", doc_id, "run-1", "test-model", "v1", values,
                                {"assigned_user": FieldProvenance("assigned_user", "DOCUMENTED" if spans else "NOT_DOCUMENTED", spans)},
                                normalized_doc=doc)

    monkeypatch.setattr(cards, "extract_component_from_text", fake_component)
    monkeypatch.setattr(cards, "extract_user_from_text", fake_user)

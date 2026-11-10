"""In-memory stand-ins for the graph store and the model-backed extractors (no Neo4j, no model)."""
import copy
import uuid

from cardgraph import cards
from cardgraph.extraction.extractor import Claim, ExtractionResult
from cardgraph.graph.store import StoreError, slug
from cardgraph.provenance import FieldProvenance, Span
from cardgraph.text import normalize_text
from cardgraph.times import parse_dt


class FakeStore:
    """Keeps what GraphStore would write; reads answer from it."""

    def __init__(self, vocab=None):
        self.cards = {}         # card_id -> card dict (label, element_id, name, aliases, content_hash, ...)
        self.edges = {}         # card_id -> [Edge]
        self.vocab = copy.deepcopy(vocab or {})
        self.writes = []
        self.systems = {}       # system_id -> {name, organization}
        self.links = []         # {link_id, system_id, card_id, valid_from, valid_to}
        self.audit_entries = []

    # cards
    def ensure_schema(self):
        pass

    def card_index(self):
        return copy.deepcopy({cid: {k: c[k] for k in ("label", "card_id", "element_id", "name", "aliases", "content_hash")}
                              for cid, c in self.cards.items()})

    def card_text(self, card_id):
        return self.cards[card_id]["raw_text"] if card_id in self.cards else None

    def vocab_values(self):
        return copy.deepcopy(self.vocab)

    def write_card(self, w):
        if w.card_id in self.cards:
            raise StoreError(f"a card with id {w.card_id!r} already exists")
        self.writes.append(w)
        self.cards[w.card_id] = {"label": w.node_label, "card_id": w.card_id, "element_id": w.element_id, "name": w.name,
                                 "aliases": w.aliases, "organization": w.organization, "content_hash": w.content_hash,
                                 "raw_text": w.raw_text, "added_at": w.added_at, "source": w.source, **w.props}
        self.edges[w.card_id] = w.edges
        for e in w.edges:
            if not e.to_element:
                values = self.vocab.setdefault(e.target_label, [])
                if e.target_key not in values:
                    values.append(e.target_key)

    def list_cards(self):
        return [{"type": c["label"], "card_id": cid, "element_id": c["element_id"], "name": c["name"], "organization": c["organization"],
                 "added_at": c["added_at"], "source": c["source"], "c1_valid": c.get("c1_valid"), "c2_claims": c.get("c2_claims"),
                 "c2_unsupported": c.get("c2_unsupported"), "c3_agreement": c.get("c3_agreement"),
                 "systems": len({l["system_id"] for l in self.links if l["card_id"] == cid})}
                for cid, c in sorted(self.cards.items(), key=lambda kv: (kv[1]["label"], kv[0]))]

    def delete_card(self, card_id, at):
        if card_id not in self.cards:
            raise StoreError(f"no card {card_id!r}")
        used = sorted({self.systems[l["system_id"]]["name"] for l in self.links if l["card_id"] == card_id})
        if used:
            raise StoreError(f"{card_id} is linked by {', '.join(used)}; remove those system links first")
        del self.cards[card_id]
        del self.edges[card_id]
        self.audit_entries.append({"action": "remove card", "card_id": card_id, "system_id": None})

    # systems
    def list_systems(self):
        return [{"system_id": sid, **s} for sid, s in sorted(self.systems.items(), key=lambda kv: kv[1]["name"])]

    def create_system(self, name, organization):
        sid = f"software_system_{slug(name)}"
        self.systems[sid] = {"name": name, "organization": organization}
        return sid

    def system_links(self, system_id):
        rows = [{"link_id": l["link_id"], "type": self.cards[l["card_id"]]["label"], "card_id": l["card_id"],
                 "valid_from": l["valid_from"], "valid_to": l["valid_to"]} for l in self.links if l["system_id"] == system_id]
        return sorted(rows, key=lambda r: (parse_dt(r["valid_from"]), r["card_id"]))

    def add_link(self, system_id, node_label, card_id, valid_from, valid_to, at):
        card = self.cards.get(card_id)
        if system_id not in self.systems or card is None or card["label"] != node_label:
            raise StoreError(f"no system {system_id!r} or no card {card_id!r}")
        link_id = uuid.uuid4().hex
        self.links.append({"link_id": link_id, "system_id": system_id, "card_id": card_id,
                           "valid_from": valid_from, "valid_to": valid_to})
        self.audit_entries.append({"action": "add link", "system_id": system_id, "card_id": card_id, "after": valid_to})
        return link_id

    def set_link_end(self, link_id, valid_to, at):
        link = next(l for l in self.links if l["link_id"] == link_id)
        self.audit_entries.append({"action": "change link end", "system_id": link["system_id"], "card_id": link["card_id"],
                                   "before": link["valid_to"], "after": valid_to})
        link["valid_to"] = valid_to

    def remove_link(self, link_id, at):
        link = next(l for l in self.links if l["link_id"] == link_id)
        self.links.remove(link)
        self.audit_entries.append({"action": "remove link", "system_id": link["system_id"], "card_id": link["card_id"]})

    def audit(self, system_id=None):
        rows = [e for e in self.audit_entries if system_id is None or e.get("system_id") == system_id]
        return [{"at": "2026-11-08T00:00:00Z", "action": e["action"], "system_id": e.get("system_id"), "card_id": e.get("card_id"),
                 "before": e.get("before"), "after": e.get("after")} for e in reversed(rows)]


EMPTY = {"intended_use": {"use_types": [], "domains": [], "user_types": []},
         "misuse": {"use_types": [], "domains": [], "user_types": []},
         "bias": {"bias_types": [], "mitigation_types": []},
         "risk": {"severity": None, "factors": [], "mitigation_types": []}}


def quoted(text, field_path, value, quote):
    start = text.index(quote)
    return Claim(field_path, value, quote, start, start + len(quote))


def stub_models(monkeypatch, identity=None, card=None, component=None, user=None):
    """Replace every model call. card(text, label, doc_id) -> (values, claims)."""
    monkeypatch.setattr(cards, "extract_identity", lambda text: ({"element_name": "", "core_name": "", "organization_name": "", **(identity or {})}, []))

    def fake_card(text, label, doc_id):
        values, claims = card(text, label, doc_id) if card else (copy.deepcopy(EMPTY), [])
        doc = normalize_text(text, doc_id)
        return ExtractionResult(label, doc_id, "run-1", "test-model", "v1", values,
                                {s: FieldProvenance(s, "DOCUMENTED" if values[s] else "NOT_DOCUMENTED") for s in values}, normalized_doc=doc, claims=claims)

    def fake_k(text, label, doc_id, k, extract_fn):
        return extract_fn(text, label, doc_id), None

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

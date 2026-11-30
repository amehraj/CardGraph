"""Export the cards in the graph after a load, for the evaluation.

Writes one JSON file per card to evaluation/runs/<run>/cards/<card_id>.json with the card's name,
organisation, run metadata (C1/C2/C3 and the other properties the loader stored on the card), every
claim edge with its value and quote, and every reference edge to another card. Read-only.

Usage: .venv/bin/python -m evaluation.export_run <run-name>
"""
import json
import sys
from pathlib import Path

from cardgraph.graph.schema import CARD_LABELS, NODE_PROPERTY
from cardgraph.graph.store import GraphStore

SKIP_PROPS = {"raw_text", "content_hash"}


def _plain(value):
    if hasattr(value, "iso_format"):
        return value.iso_format()
    return value


def export(run: str) -> Path:
    out = Path(__file__).resolve().parent / "runs" / run / "cards"
    out.mkdir(parents=True, exist_ok=True)
    store = GraphStore()
    try:
        cards = store._read(
            "MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels) "
            "OPTIONAL MATCH (o:Organization)-->(n) "
            "RETURN labels(n)[0] AS label, properties(n) AS props, o.organization_name AS organization",
            labels=list(CARD_LABELS))
        for card in cards:
            props = card["props"]
            card_id = props["card_id"]
            claims = store._read(
                "MATCH (n {card_id: $card})-[r]->(v) WHERE any(l IN labels(v) WHERE l IN $values) "
                "RETURN type(r) AS relationship, labels(v)[0] AS label, properties(v) AS value, r.quote AS quote",
                card=card_id, values=list(NODE_PROPERTY))
            references = store._read(
                "MATCH (n {card_id: $card})-[r]->(t) WHERE t.card_id IS NOT NULL "
                "RETURN type(r) AS relationship, t.card_id AS target, r.quote AS quote",
                card=card_id)
            roles = store._read(
                "MATCH (role:Software_User_Role_Type)-[r:HAS_ACCESS]->(n {card_id: $card}) "
                "RETURN role.software_user_role AS role, r.quote AS quote", card=card_id)
            doc = {
                "card_id": card_id,
                "label": card["label"],
                "name": props.get("name"),
                "organization": card["organization"],
                "properties": {k: _plain(v) for k, v in props.items() if k not in SKIP_PROPS},
                "claims": [{"relationship": c["relationship"], "label": c["label"],
                            "value": c["value"].get(NODE_PROPERTY[c["label"]]), "quote": c["quote"]}
                           for c in claims],
                "references": references,
                "access_roles": roles,
            }
            (out / f"{card_id}.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"exported {len(cards)} cards to {out}")
    finally:
        store.close()
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m evaluation.export_run <run-name>")
    export(sys.argv[1])

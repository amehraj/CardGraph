"""Rebuild a run's graph from its export, without model calls.

Writes every card of evaluation/runs/<run>/cards/ (name, aliases, organisation, stored properties, claim edges with
their quotes, user-role access edges, references to other cards) and the system links of corpus/systems/ into an
empty graph, so that the graph-based scripts (compliance_eval, translation_eval, inventory, requirement_change) can
be repeated for a run whose graph is no longer loaded. Refuses to write into a graph that is not empty.
The card text is not part of the export; card nodes get an empty text and a content hash marking the replay.

Usage: .venv/bin/python -m evaluation.replay_run <run-name>
"""
import json
import sys
from pathlib import Path

from cardgraph.cards import element_id_for
from cardgraph.graph.schema import KNOWN_RELATIONSHIPS
from cardgraph.graph.store import CardWrite, Edge, GraphStore
from cardgraph.systems import load_system_files

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ORDER = ["Data", "AI_Model", "Software_User", "Software_Component"]


def replay(run: str) -> None:
    cards = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "runs" / run / "cards").glob("*.json"))]
    if not cards:
        raise SystemExit(f"no export for run {run!r}")
    store = GraphStore()
    try:
        if store._read("MATCH (n) RETURN count(n) AS c")[0]["c"]:
            raise SystemExit("the graph is not empty; empty it before a replay")
        for card in sorted(cards, key=lambda c: (ORDER.index(c["label"]), c["card_id"])):
            props = dict(card["properties"])
            for key in ("card_id", "name", "aliases", "added_at", "source", "content_hash", "raw_text"):
                props.pop(key, None)
            props = {k: v for k, v in props.items() if not k.endswith("_id") or k in ("extraction_run_id",)}
            edges = [Edge(c["relationship"], c["label"], c["value"], {"quote": c["quote"]} if c["quote"] else {})
                     for c in card["claims"]]
            edges += [Edge("HAS_ACCESS", "Software_User_Role_Type", r["role"], {"quote": r["quote"]} if r["quote"] else {},
                           incoming=True) for r in card.get("access_roles", [])]
            store.write_card(CardWrite(
                node_label=card["label"], element_id=element_id_for(card["card_id"], card["label"]),
                card_id=card["card_id"], added_at=card["properties"]["added_at"], name=card["name"],
                aliases=card["properties"].get("aliases") or [], organization=card["organization"],
                content_hash=f"replayed:{run}:{card['card_id']}", raw_text="",
                source=f"replay of {run}", props=props, edges=edges))
        for card in cards:
            for ref in card["references"]:
                if ref["relationship"] not in KNOWN_RELATIONSHIPS:
                    raise SystemExit(f"unknown relationship {ref['relationship']!r} in {card['card_id']}")
                store._write(lambda tx, c=card["card_id"], r=ref: tx.run(
                    f"MATCH (n {{card_id: $card}}), (t {{card_id: $target}}) MERGE (n)-[e:{r['relationship']}]->(t) "
                    "SET e.quote = $quote", card=c, target=r["target"], quote=r["quote"]).consume())
        links = load_system_files(store, ROOT / "corpus" / "systems")
        print(f"replayed {len(cards)} cards of {run}; system links: {links}")
    finally:
        store.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    replay(sys.argv[1])

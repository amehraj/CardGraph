"""
Neo4j access. The graph is the source of truth (model: graph/schema.py).

Cards: one node per card, holding its text, name, aliases, C1/C2/C3 and when it was added;
its claims, references and organisation edge start at that node. A card has no validity.
Systems: Software_System nodes owned by an Organization; their dated links to cards are
the only validity. Every link change, and every removal of a card, writes a standalone
Audit_Entry node (no edges; for viewing).

Each write runs in one transaction, so a failure never leaves half a change. A card id is
unique across all card types; removing a card is refused while a system links to it.
"""
import json
import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase

from .. import config
from .schema import CARD_LABELS, ENTITY_ID_PROP, NODE_PROPERTY, ORG_EDGE, SYSTEM_EDGE

_LABEL_FILTER = " OR ".join(f"n:{label}" for label in CARD_LABELS)
_ELEMENT_ID = "coalesce(" + ", ".join(f"n.{ENTITY_ID_PROP[label]}" for label in CARD_LABELS) + ")"
_SYSTEM_RELS = sorted(SYSTEM_EDGE.values())
_VALUE_LABELS = sorted(NODE_PROPERTY)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


class StoreError(ValueError):
    """A change the graph refuses (e.g. removing a card a system still links to)."""


@dataclass
class Edge:
    """One edge of a new card. target_key is a value (value node, MERGEd by value) or,
    with to_element, an element id (another card's node, must exist). incoming: the edge
    points from the target to the card (HAS_ACCESS)."""
    rel: str
    target_label: str
    target_key: str
    props: Dict[str, Any] = field(default_factory=dict)
    incoming: bool = False
    to_element: bool = False


@dataclass
class CardWrite:
    node_label: str
    element_id: str
    card_id: str
    added_at: str
    name: str
    aliases: List[str]
    organization: Optional[str]          # owning/developing organisation (AI model, data)
    content_hash: str
    raw_text: str
    source: str                          # file path, or "interface"
    props: Dict[str, Any]                # metrics and run metadata stored on the card
    edges: List[Edge] = field(default_factory=list)


def _audit(tx, action: str, at: str, system_id: Optional[str], card_id: str,
           before: Optional[dict] = None, after: Optional[dict] = None) -> None:
    """An Audit_Entry is a standalone node (no edges, so it stays out of the card graph);
    a system's entries are found by their system_id."""
    tx.run(
        "CREATE (e:Audit_Entry {at: datetime($at), action: $action, card_id: $card, system_id: $sid, "
        "before: $before, after: $after})",
        at=at, action=action, card=card_id, sid=system_id,
        before=json.dumps(before) if before else None, after=json.dumps(after) if after else None).consume()


def _delete_orphan_values(tx) -> None:
    """Value nodes and organisations left without any edge after a removal."""
    tx.run("MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels) AND NOT (n)--() DELETE n",
           labels=_VALUE_LABELS + ["Organization"]).consume()


class GraphStore:
    def __init__(self, uri: str = None, username: str = None, password: str = None):
        self._driver = GraphDatabase.driver(uri or config.NEO4J_URI,
                                            auth=(username or config.NEO4J_USERNAME, password or config.NEO4J_PASSWORD))

    def close(self) -> None:
        self._driver.close()

    def _read(self, cypher: str, **params) -> List[Dict[str, Any]]:
        with self._driver.session() as session:
            return session.execute_read(lambda tx: tx.run(cypher, **params).data())

    def _write(self, fn) -> Any:
        with self._driver.session() as session:
            return session.execute_write(fn)

    def ensure_schema(self) -> None:
        stmts = [f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE" for label, prop in ENTITY_ID_PROP.items()]
        stmts += [f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE" for label, prop in NODE_PROPERTY.items()]
        with self._driver.session() as session:
            for stmt in stmts:
                session.run(stmt).consume()

    # ---- cards: reads ---------------------------------------------------------

    def vocab_values(self) -> Dict[str, List[str]]:
        """Every value node's value, per value-node label."""
        return {label: sorted(r["v"] for r in self._read(f"MATCH (n:{label}) RETURN n.{prop} AS v") if r["v"])
                for label, prop in NODE_PROPERTY.items()}

    def card_index(self) -> Dict[str, Dict[str, Any]]:
        """card_id -> {label, card_id, element_id, name, aliases, content_hash} for every card."""
        rows = self._read(
            f"MATCH (n) WHERE {_LABEL_FILTER} RETURN labels(n)[0] AS label, n.card_id AS card_id, "
            f"{_ELEMENT_ID} AS element_id, n.name AS name, n.aliases AS aliases, n.content_hash AS content_hash")
        return {r["card_id"]: {**r, "aliases": r["aliases"] or []} for r in rows}

    def card_text(self, card_id: str) -> Optional[str]:
        rows = self._read(f"MATCH (n) WHERE ({_LABEL_FILTER}) AND n.card_id = $card RETURN n.raw_text AS t", card=card_id)
        return rows[0]["t"] if rows else None

    def list_cards(self) -> List[Dict[str, Any]]:
        """One row per card: type, id, name, organisation, when added, source, C1/C2/C3, and in how many systems it is used."""
        return self._read(
            f"MATCH (n) WHERE {_LABEL_FILTER} "
            "OPTIONAL MATCH (o:Organization)-[r]->(n) WHERE type(r) IN $orgrels "
            "OPTIONAL MATCH (s:Software_System)-[l]->(n) WHERE type(l) IN $rels "
            f"RETURN labels(n)[0] AS type, n.card_id AS card_id, {_ELEMENT_ID} AS element_id, n.name AS name, "
            "collect(DISTINCT o.organization_name)[0] AS organization, toString(n.added_at) AS added_at, n.source AS source, "
            "n.c1_valid AS c1_valid, n.c2_claims AS c2_claims, n.c2_unsupported AS c2_unsupported, n.c3_agreement AS c3_agreement, "
            "count(DISTINCT s) AS systems ORDER BY type, card_id", rels=_SYSTEM_RELS, orgrels=sorted(ORG_EDGE.values()))

    # ---- cards: writes --------------------------------------------------------

    def write_card(self, w: CardWrite) -> None:
        """Create the card with all its edges; refused if a card with this id already exists."""
        def run(tx):
            exists = tx.run(f"MATCH (n) WHERE ({_LABEL_FILTER}) AND n.card_id = $card RETURN count(n) AS c", card=w.card_id).single()["c"]
            if exists:
                raise StoreError(f"a card with id {w.card_id!r} already exists")
            tx.run(
                f"CREATE (n:{w.node_label} {{{ENTITY_ID_PROP[w.node_label]}: $id, card_id: $card, added_at: datetime($at), "
                "name: $name, aliases: $aliases, content_hash: $hash, raw_text: $text, source: $source}) SET n += $props",
                id=w.element_id, card=w.card_id, at=w.added_at, name=w.name, aliases=w.aliases, hash=w.content_hash,
                text=w.raw_text, source=w.source, props=w.props).consume()
            match = f"MATCH (n:{w.node_label} {{{ENTITY_ID_PROP[w.node_label]}: $id}})"
            if w.organization and w.node_label in ORG_EDGE:
                tx.run(f"{match} MERGE (o:Organization {{organization_id: $org_id}}) ON CREATE SET o.organization_name = $org "
                       f"MERGE (o)-[:{ORG_EDGE[w.node_label]}]->(n)",
                       id=w.element_id, org_id=f"organization_{slug(w.organization)}", org=w.organization).consume()
            for e in w.edges:
                if e.to_element:
                    target = f"MATCH (t:{e.target_label} {{{ENTITY_ID_PROP[e.target_label]}: $key}})"
                else:
                    target = f"MERGE (t:{e.target_label} {{{NODE_PROPERTY[e.target_label]}: $key}})"
                pattern = f"(t)-[r:{e.rel}]->(n)" if e.incoming else f"(n)-[r:{e.rel}]->(t)"
                tx.run(f"{match} {target} MERGE {pattern} SET r += $props", id=w.element_id, key=e.target_key, props=e.props).consume()
        self._write(run)

    def delete_card(self, card_id: str, at: str) -> None:
        """Remove a card with its claims; refused while a system links to it."""
        def run(tx):
            row = tx.run(
                f"MATCH (n) WHERE ({_LABEL_FILTER}) AND n.card_id = $card "
                "OPTIONAL MATCH (s:Software_System)-[l]->(n) WHERE type(l) IN $rels "
                "RETURN count(DISTINCT n) AS found, collect(DISTINCT s.software_system) AS systems",
                card=card_id, rels=_SYSTEM_RELS).single()
            if not row["found"]:
                raise StoreError(f"no card {card_id!r}")
            if row["systems"]:
                raise StoreError(f"{card_id} is linked by {', '.join(row['systems'])}; remove those system links first")
            tx.run(f"MATCH (n) WHERE ({_LABEL_FILTER}) AND n.card_id = $card DETACH DELETE n", card=card_id).consume()
            _delete_orphan_values(tx)
            _audit(tx, "remove card", at, None, card_id)
        self._write(run)

    # ---- systems ----------------------------------------------------------------

    def list_systems(self) -> List[Dict[str, Any]]:
        return self._read(
            "MATCH (s:Software_System) OPTIONAL MATCH (o:Organization)-[:HAS_DEVELOPED_SOFTWARE_SYSTEM]->(s) "
            "RETURN s.software_system_id AS system_id, s.software_system AS name, o.organization_name AS organization ORDER BY name")

    def create_system(self, name: str, organization: str) -> str:
        system_id = f"software_system_{slug(name)}"

        def run(tx):
            tx.run(
                "MERGE (s:Software_System {software_system_id: $sid}) SET s.software_system = $name "
                "MERGE (o:Organization {organization_id: $oid}) ON CREATE SET o.organization_name = $org "
                "MERGE (o)-[:HAS_DEVELOPED_SOFTWARE_SYSTEM]->(s)",
                sid=system_id, name=name, oid=f"organization_{slug(organization)}", org=organization).consume()
        self._write(run)
        return system_id

    def system_links(self, system_id: str) -> List[Dict[str, Any]]:
        """Every link of a system: card, type, dates, oldest start first."""
        return self._read(
            "MATCH (s:Software_System {software_system_id: $sid})-[l]->(n) WHERE type(l) IN $rels "
            "RETURN l.link_id AS link_id, labels(n)[0] AS type, n.card_id AS card_id, "
            "toString(l.valid_from) AS valid_from, toString(l.valid_to) AS valid_to ORDER BY l.valid_from, card_id",
            sid=system_id, rels=_SYSTEM_RELS)

    def add_link(self, system_id: str, node_label: str, card_id: str, valid_from: str, valid_to: Optional[str], at: str) -> str:
        link_id = uuid.uuid4().hex

        def run(tx):
            row = tx.run(
                f"MATCH (s:Software_System {{software_system_id: $sid}}), (n:{node_label} {{card_id: $card}}) "
                f"CREATE (s)-[l:{SYSTEM_EDGE[node_label]} {{link_id: $lid, valid_from: datetime($vf), "
                "valid_to: CASE WHEN $vt IS NULL THEN null ELSE datetime($vt) END, recorded_at: datetime($at)}]->(n) "
                "RETURN n.card_id AS card",
                sid=system_id, card=card_id, lid=link_id, vf=valid_from, vt=valid_to, at=at).single()
            if row is None:
                raise StoreError(f"no system {system_id!r} or no card {card_id!r}")
            _audit(tx, "add link", at, system_id, card_id, after={"valid_from": valid_from, "valid_to": valid_to})
        self._write(run)
        return link_id

    def set_link_end(self, link_id: str, valid_to: Optional[str], at: str) -> None:
        def run(tx):
            row = tx.run(
                "MATCH (s:Software_System)-[l {link_id: $lid}]->(n) "
                "WITH s, l, n, toString(l.valid_to) AS before "
                "SET l.valid_to = CASE WHEN $vt IS NULL THEN null ELSE datetime($vt) END, l.recorded_at = datetime($at) "
                "RETURN s.software_system_id AS sid, n.card_id AS card, before",
                lid=link_id, vt=valid_to, at=at).single()
            if row is None:
                raise StoreError(f"no link {link_id!r}")
            _audit(tx, "change link end", at, row["sid"], row["card"], before={"valid_to": row["before"]}, after={"valid_to": valid_to})
        self._write(run)

    def remove_link(self, link_id: str, at: str) -> None:
        def run(tx):
            row = tx.run(
                "MATCH (s:Software_System)-[l {link_id: $lid}]->(n) "
                "WITH s, l, n, toString(l.valid_from) AS vf, toString(l.valid_to) AS vt DELETE l "
                "RETURN s.software_system_id AS sid, n.card_id AS card, vf, vt",
                lid=link_id).single()
            if row is None:
                raise StoreError(f"no link {link_id!r}")
            _audit(tx, "remove link", at, row["sid"], row["card"], before={"valid_from": row["vf"], "valid_to": row["vt"]})
        self._write(run)

    def audit(self, system_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Audit entries, newest first; one system's link changes, or all entries."""
        where = "WHERE e.system_id = $sid" if system_id else ""
        return self._read(
            f"MATCH (e:Audit_Entry) {where} "
            "RETURN toString(e.at) AS at, e.action AS action, e.system_id AS system_id, e.card_id AS card_id, "
            "e.before AS before, e.after AS after ORDER BY e.at DESC", sid=system_id)

"""
Neo4j access for cards. The graph is the source of truth: a card's text is stored
on its Card_Version node, next to its validity dates and its C1/C2/C3 numbers.

  (:Organization)-[:HAS_DEVELOPED_SOFTWARE_SYSTEM]->(:Software_System)-[:HAS_AI_MODEL|...]->(element)
  (element)-[:HAS_VERSION]->(:Card_Version {version_id "<element_id>@<label>", label,
      valid_from, valid_to, content_hash, raw_text, source, metrics...})
  (:Card_Version)-[claim edge {quote, span_start, span_end, ...}]->(value node | other element)
  (role)-[:HAS_ACCESS]->(:Card_Version of a component)

A version is written in one transaction (identity, previous version's valid_to,
the new version and all its edges), so a failure never leaves half a version.
Stored versions are never rewritten; only valid_to of the latest one changes.
"""
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase

from .. import config
from .schema import ENTITY_ID_PROP, NAME_PROP, NODE_PROPERTY, ORG_EDGE, SYSTEM_EDGE

_CARD_LABELS = ("AI_Model", "Data", "Software_Component", "Software_User")
_LABEL_FILTER = " OR ".join(f"n:{label}" for label in _CARD_LABELS)
_ELEMENT_ID = "coalesce(" + ", ".join(f"n.{ENTITY_ID_PROP[label]}" for label in _CARD_LABELS) + ")"
_NAME = "coalesce(" + ", ".join(f"n.{NAME_PROP[label]}" for label in _CARD_LABELS) + ")"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


@dataclass
class Edge:
    """One edge of a new version. target_key is a value (value node, MERGEd by value) or,
    with to_element, an element id (identity node, must exist). incoming: the edge points
    from the target to the version (HAS_ACCESS)."""
    rel: str
    target_label: str
    target_key: str
    props: Dict[str, Any] = field(default_factory=dict)
    incoming: bool = False
    to_element: bool = False


@dataclass
class VersionWrite:
    node_label: str
    element_id: str
    card_id: str
    name: str
    aliases: List[str]
    organization: Optional[str]          # owning/developing organisation (AI model, data)
    version_label: str
    valid_from: str
    content_hash: str
    raw_text: str
    source: str                          # file path, or "interface"
    props: Dict[str, Any]                # metrics and run metadata stored on the version
    close_version_id: Optional[str]      # previous latest version, ended at valid_from
    edges: List[Edge] = field(default_factory=list)


class GraphStore:
    def __init__(self, uri: str = None, username: str = None, password: str = None):
        self._driver = GraphDatabase.driver(uri or config.NEO4J_URI,
                                            auth=(username or config.NEO4J_USERNAME, password or config.NEO4J_PASSWORD))
        self.organization = config.SCENARIO_ORGANIZATION
        self.system = config.SOFTWARE_SYSTEM

    def close(self) -> None:
        self._driver.close()

    def _read(self, cypher: str, **params) -> List[Dict[str, Any]]:
        with self._driver.session() as session:
            return session.execute_read(lambda tx: tx.run(cypher, **params).data())

    def ensure_schema(self) -> None:
        stmts = [f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE" for label, prop in ENTITY_ID_PROP.items()]
        stmts += [f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE" for label, prop in NODE_PROPERTY.items()]
        stmts.append("CREATE CONSTRAINT IF NOT EXISTS FOR (n:Card_Version) REQUIRE n.version_id IS UNIQUE")
        with self._driver.session() as session:
            for stmt in stmts:
                session.run(stmt).consume()

    # ---- reads ---------------------------------------------------------------

    def vocab_values(self) -> Dict[str, List[str]]:
        """Every value node's value, per value-node label."""
        return {label: sorted(r["v"] for r in self._read(f"MATCH (n:{label}) RETURN n.{prop} AS v") if r["v"])
                for label, prop in NODE_PROPERTY.items()}

    def card_index(self) -> Dict[str, Dict[str, Any]]:
        """card_id -> {label, element_id, name, aliases} for every card in the graph."""
        rows = self._read(f"MATCH (n) WHERE {_LABEL_FILTER} RETURN labels(n)[0] AS label, n.card_id AS card_id, "
                          f"{_ELEMENT_ID} AS element_id, {_NAME} AS name, n.aliases AS aliases")
        return {r["card_id"]: {**r, "aliases": r["aliases"] or []} for r in rows}

    def versions(self, element_id: str) -> List[Dict[str, Any]]:
        """All versions of a card, oldest first, without their text."""
        rows = self._read(
            f"MATCH (n)-[:HAS_VERSION]->(v:Card_Version) WHERE {_ELEMENT_ID} = $id "
            "WITH v ORDER BY v.valid_from "  # order on the datetime, not on its string form
            "RETURN v {.*, valid_from: toString(v.valid_from), valid_to: toString(v.valid_to)} AS v", id=element_id)
        return [{k: val for k, val in r["v"].items() if k != "raw_text"} for r in rows]

    def version_text(self, version_id: str) -> Optional[str]:
        rows = self._read("MATCH (v:Card_Version {version_id: $id}) RETURN v.raw_text AS t", id=version_id)
        return rows[0]["t"] if rows else None

    def list_cards(self) -> List[Dict[str, Any]]:
        """One row per card: its type, id, name, number of versions and its latest version."""
        return self._read(
            f"MATCH (n)-[:HAS_VERSION]->(v:Card_Version) WHERE {_LABEL_FILTER} "
            "WITH n, v ORDER BY v.valid_from WITH n, collect(v) AS vs WITH n, vs, vs[size(vs) - 1] AS latest "
            f"RETURN labels(n)[0] AS type, n.card_id AS card_id, {_ELEMENT_ID} AS element_id, {_NAME} AS name, "
            "size(vs) AS versions, latest.label AS version, latest.version_id AS version_id, "
            "toString(latest.valid_from) AS valid_from, toString(latest.valid_to) AS valid_to, "
            "latest.c1_valid AS c1_valid, latest.c2_claims AS c2_claims, latest.c2_unsupported AS c2_unsupported, "
            "latest.c3_agreement AS c3_agreement ORDER BY type, card_id")

    # ---- writes --------------------------------------------------------------

    def set_valid_to(self, version_id: str, valid_to: Optional[str]) -> None:
        with self._driver.session() as session:
            session.execute_write(lambda tx: tx.run(
                "MATCH (v:Card_Version {version_id: $id}) "
                "SET v.valid_to = CASE WHEN $vt IS NULL THEN null ELSE datetime($vt) END",
                id=version_id, vt=valid_to).consume())

    def write_version(self, w: VersionWrite) -> None:
        with self._driver.session() as session:
            session.execute_write(lambda tx: self._write(tx, w))

    def _write(self, tx, w: VersionWrite) -> None:
        id_prop, name_prop = ENTITY_ID_PROP[w.node_label], NAME_PROP[w.node_label]
        version_id = f"{w.element_id}@{w.version_label}"
        tx.run(
            "MERGE (o:Organization {organization_id: $org_id}) SET o.organization_name = $org "
            "MERGE (s:Software_System {software_system_id: $sys_id}) SET s.software_system = $sys "
            "MERGE (o)-[:HAS_DEVELOPED_SOFTWARE_SYSTEM]->(s)",
            org_id=f"organization_{slug(self.organization)}", org=self.organization,
            sys_id=f"software_system_{slug(self.system)}", sys=self.system).consume()
        tx.run(
            f"MERGE (n:{w.node_label} {{{id_prop}: $id}}) SET n.card_id = $card_id, n.{name_prop} = $name, n.aliases = $aliases "
            f"WITH n MATCH (s:Software_System {{software_system_id: $sys_id}}) MERGE (s)-[:{SYSTEM_EDGE[w.node_label]}]->(n)",
            id=w.element_id, card_id=w.card_id, name=w.name, aliases=w.aliases, sys_id=f"software_system_{slug(self.system)}").consume()
        if w.organization and w.node_label in ORG_EDGE:
            tx.run(
                f"MATCH (n:{w.node_label} {{{id_prop}: $id}}) "
                "MERGE (o:Organization {organization_id: $org_id}) ON CREATE SET o.organization_name = $org "
                f"MERGE (o)-[:{ORG_EDGE[w.node_label]}]->(n)",
                id=w.element_id, org_id=f"organization_{slug(w.organization)}", org=w.organization).consume()
        if w.close_version_id:  # the previous version ends where this one starts, unless it already ended earlier
            tx.run(
                "MATCH (p:Card_Version {version_id: $id}) "
                "SET p.valid_to = CASE WHEN p.valid_to IS NOT NULL AND p.valid_to < datetime($at) THEN p.valid_to ELSE datetime($at) END",
                id=w.close_version_id, at=w.valid_from).consume()
        tx.run(
            f"MATCH (n:{w.node_label} {{{id_prop}: $id}}) "
            "CREATE (v:Card_Version {version_id: $vid, label: $label, valid_from: datetime($vf), valid_to: null, "
            "content_hash: $hash, raw_text: $text, source: $source}) SET v += $props "
            "CREATE (n)-[:HAS_VERSION]->(v)",
            id=w.element_id, vid=version_id, label=w.version_label, vf=w.valid_from, hash=w.content_hash,
            text=w.raw_text, source=w.source, props=w.props).consume()
        for e in w.edges:
            if e.to_element:
                target = f"MATCH (t:{e.target_label} {{{ENTITY_ID_PROP[e.target_label]}: $key}})"
            else:
                target = f"MERGE (t:{e.target_label} {{{NODE_PROPERTY[e.target_label]}: $key}})"
            pattern = f"(t)-[r:{e.rel}]->(v)" if e.incoming else f"(v)-[r:{e.rel}]->(t)"
            tx.run(f"MATCH (v:Card_Version {{version_id: $vid}}) {target} MERGE {pattern} SET r += $props",
                   vid=version_id, key=e.target_key, props=e.props).consume()

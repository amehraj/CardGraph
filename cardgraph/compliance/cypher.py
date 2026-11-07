"""
Deterministic Cypher for a rule over the versioned graph. The model never writes
Cypher: a validated rule {analysisNode, applies_to, must, must_not} is translated
here, in code.

A condition's logical path (schema_graph.find_path) is mapped onto the stored graph:
- an element's claims hang off its Card_Version, so a hop into a claim edge
  first goes (identity)-[:HAS_VERSION]->(version) and the version must be valid
  at $asof (valid_from <= asof < valid_to, open end = still valid);
- structural edges (HAS_DATA, ...) stay between identity nodes;
- HAS_ACCESS is owned by the component card: (role)-[:HAS_ACCESS]->(version).
Aliases are shared by edge-path prefix, so two conditions through the same
dataset must hold on the same dataset; the final attribute node of every
condition is its own alias, so "has mitigation A and B" needs two edges.
applies_to / must / must_not are separate EXISTS blocks sharing only the
analysis element. Values are query parameters, never pasted into the string.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple

from ..graph.schema import ENTITY_ID_PROP, NODE_PROPERTY, STRUCTURAL_RELATIONSHIPS, VERSIONED_LABELS
from .schema_graph import find_path

_TAGS = (("applies_to", "ap"), ("must", "mu"), ("must_not", "mn"))


def valid_at(alias: str) -> str:
    return f"{alias}.valid_from <= datetime($asof) AND ({alias}.valid_to IS NULL OR {alias}.valid_to > datetime($asof))"


@dataclass
class Block:
    patterns: List[str] = field(default_factory=list)
    conds: List[str] = field(default_factory=list)
    params: Dict[str, Any] = field(default_factory=dict)
    edges: List[Tuple[str, str]] = field(default_factory=list)  # (final-edge variable, "REL = value") per condition
    link_rels: Set[str] = field(default_factory=set)            # claim edges that point at another element

    def match(self) -> str:
        where = f" WHERE {' AND '.join(self.conds)}" if self.conds else ""
        return "MATCH " + ", ".join(self.patterns) + where

    def exists(self) -> str:
        return "EXISTS { " + self.match() + " }"


def build_block(analysis_node: str, targets: List[dict], tag: str) -> Block:
    b = Block()
    nodes: Dict[tuple, str] = {(): "a"}
    versions: Dict[tuple, str] = {(): "av"} if analysis_node in VERSIONED_LABELS else {}
    seen = set()

    def version_of(prefix: tuple) -> str:
        if prefix not in versions:
            alias = f"{tag}v{len(versions)}"
            b.patterns.append(f"({nodes[prefix]})-[:HAS_VERSION]->({alias}:Card_Version)")
            b.conds.append(valid_at(alias))
            versions[prefix] = alias
        return versions[prefix]

    for i, target in enumerate(targets):
        path = find_path(analysis_node, target["targetRelationship"], target["targetNode"])
        prefix: tuple = ()
        for j, edge in enumerate(path):
            frm, rel, to = edge
            nxt = prefix + (edge,)
            src = nodes[prefix]
            last = j == len(path) - 1
            if last:
                param = f"{tag}{i}"
                b.params[param] = target["targetValue"]
                dst = f"{tag}t{i}"
                dst_pat = f"({dst}:{to} {{{NODE_PROPERTY[to]}: ${param}}})"
                evar = f"{tag}r{i}"
                b.edges.append((evar, f"{rel} = {target['targetValue']}"))
            else:
                dst = nodes.setdefault(nxt, f"{tag}n{len(nodes)}")
                dst_pat = f"({dst}:{to})"
                evar = ""
            if rel == "HAS_ACCESS":  # role -> the component's version; the component identity hangs off that version
                cv = f"{tag}v{len(versions)}"
                versions[nxt] = cv
                key = (src, rel, dst)
                if key not in seen:
                    seen.add(key)
                    b.patterns += [f"({src})-[:HAS_ACCESS]->({cv}:Card_Version)", f"{dst_pat}-[:HAS_VERSION]->({cv})"]
                    b.conds.append(valid_at(cv))
            else:
                owner = src if rel in STRUCTURAL_RELATIONSHIPS else version_of(prefix)
                if rel not in STRUCTURAL_RELATIONSHIPS and to in VERSIONED_LABELS:
                    b.link_rels.add(rel)
                key = (owner, rel, dst)
                if last or key not in seen:
                    seen.add(key)
                    b.patterns.append(f"({owner})-[{evar}:{rel}]->{dst_pat}")
            prefix = nxt
    return b


@dataclass
class RuleQueries:
    analysis_node: str
    violators: str
    applicable: str
    params: Dict[str, Any]
    blocks: Dict[str, Block]
    link_rels: Set[str]


def _root(analysis_node: str) -> str:
    if analysis_node in VERSIONED_LABELS:
        return f"MATCH (a:{analysis_node})-[:HAS_VERSION]->(av:Card_Version)"
    return f"MATCH (a:{analysis_node})"


def build_rule_queries(rule: dict) -> RuleQueries:
    analysis_node = rule["analysisNode"]
    blocks = {name: build_block(analysis_node, rule[name], tag) for name, tag in _TAGS if rule.get(name)}
    versioned = analysis_node in VERSIONED_LABELS
    where = [valid_at("av")] if versioned else []
    if "applies_to" in blocks:
        where.append(blocks["applies_to"].exists())
    obligations = []
    if "must" in blocks:
        obligations.append("NOT " + blocks["must"].exists())
    if "must_not" in blocks:
        obligations.append(blocks["must_not"].exists())
    id_prop = ENTITY_ID_PROP.get(analysis_node, f"{analysis_node.lower()}_id")
    version_col = "av.version_id" if versioned else "null"
    base = _root(analysis_node)
    violators = (
        f"{base} WHERE {' AND '.join(where + ['(' + ' OR '.join(obligations) + ')'])} "
        f"RETURN a.{id_prop} AS element, {version_col} AS version ORDER BY element"
    )
    applicable = f"{base}{' WHERE ' + ' AND '.join(where) if where else ''} RETURN count(DISTINCT a) AS n"
    params: Dict[str, Any] = {}
    for b in blocks.values():
        params.update(b.params)
    return RuleQueries(analysis_node, violators, applicable, params, blocks,
                       set().union(*(b.link_rels for b in blocks.values())) if blocks else set())


def evidence_query(queries: RuleQueries, block_name: str) -> str:
    """Quotes behind one violating element's matches of a block (applies_to or
    must_not): the claim edge into each condition's attribute node. Parameter: $element."""
    block = queries.blocks[block_name]
    id_prop = ENTITY_ID_PROP[queries.analysis_node]
    versioned = queries.analysis_node in VERSIONED_LABELS
    where = f"a.{id_prop} = $element" + (f" AND {valid_at('av')}" if versioned else "")
    cols = ", ".join(f"{var}.quote AS q{i}" for i, (var, _) in enumerate(block.edges))
    return f"{_root(queries.analysis_node)} WHERE {where} {block.match()} RETURN DISTINCT {cols}"

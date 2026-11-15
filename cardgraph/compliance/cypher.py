"""
Deterministic Cypher for a rule, built in code (the model never writes Cypher). Two modes:

- "systems": the rule is checked against the cards that software systems use at moment
  $asof (optionally one system, $system). The analysis element is one system link:
  (s:Software_System)-[link valid at $asof]->(a:Card). Every hop to another card stays
  inside the same system s:
    - a system edge (HAS_DATA, ...) from s: a link of s valid at $asof;
    - a reference edge (TRAINED_ON, ACCESS_*, ASSIGNED_USER) from a card: the referenced
      card, only when s links to it at $asof;
    - HAS_ACCESS (role -> component): a component s links to at $asof.
- "catalog": every card, no systems and no date; a reference edge reaches the referenced card.

A condition's logical path comes from schema_graph.find_path. Aliases are shared by
edge-path prefix, so two conditions through the same dataset must hold on the same dataset;
the final attribute node of every condition is its own alias. applies_to / must /
must_not are separate EXISTS blocks sharing the analysis element (and system). Values are
query parameters, never pasted into the string.

Silence never decides a verdict (2026-11-15): every condition also has a value-free twin
("documented": the same path, with any value at the end). A must / must_not block is *silent*
for an element when the block does not hold, every one of its conditions either holds on its
own or has no value at all for its attribute, and at least one has no value at all. An
applicable element is
  - a violator     when its must block does not hold and is not silent, or its must_not block holds;
  - not documented when it is no violator and its must or must_not block is silent (the card says
                   nothing about that attribute, or that section failed);
  - meets the rule otherwise.
So a card that names another value for one must condition violates the rule even if it is
silent on a second condition.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple

from ..graph.schema import CARD_LABELS, NODE_PROPERTY, REFERENCE_RELATIONSHIPS, SYSTEM_EDGE
from .schema_graph import find_path

_TAGS = (("applies_to", "ap"), ("must", "mu"), ("must_not", "mn"))
_SYSTEM_RELS = set(SYSTEM_EDGE.values())
MODES = ("systems", "catalog")
ANALYSIS_NODES = {"systems": set(CARD_LABELS) | {"Software_System"}, "catalog": set(CARD_LABELS)}


class UnsupportedRule(ValueError):
    """The rule's analysis element cannot be checked in this mode."""


def valid_at(alias: str) -> str:
    return f"{alias}.valid_from <= datetime($asof) AND ({alias}.valid_to IS NULL OR {alias}.valid_to > datetime($asof))"


@dataclass
class Block:
    patterns: List[str] = field(default_factory=list)
    conds: List[str] = field(default_factory=list)
    params: Dict[str, Any] = field(default_factory=dict)
    edges: List[Tuple[str, str]] = field(default_factory=list)  # (final-edge variable, "REL = value") per condition
    link_rels: Set[str] = field(default_factory=set)            # reference edges used (for stale-link warnings)

    def match(self) -> str:
        where = f" WHERE {' AND '.join(self.conds)}" if self.conds else ""
        return "MATCH " + ", ".join(self.patterns) + where

    def exists(self) -> str:
        return "EXISTS { " + self.match() + " }"


def build_block(analysis_node: str, targets: List[dict], tag: str, mode: str, any_value: bool = False) -> Block:
    """any_value: the "documented" twin, the same paths ending at any node of the attribute's label."""
    b = Block()
    root = "s" if analysis_node == "Software_System" else "a"
    nodes: Dict[tuple, str] = {(): root}
    counter = [0]

    def fresh(kind: str) -> str:
        counter[0] += 1
        return f"{tag}{kind}{counter[0]}"

    def used_by_system(card: str, label: str) -> None:
        """In systems mode the card must be linked by the analysed system at $asof."""
        if mode == "systems":
            lk = fresh("l")
            b.conds.append(f"EXISTS {{ MATCH (s)-[{lk}:{SYSTEM_EDGE[label]}]->({card}) WHERE {valid_at(lk)} }}")

    for i, target in enumerate(targets):
        path = find_path(analysis_node, target["targetRelationship"], target["targetNode"])
        prefix: tuple = ()
        for j, edge in enumerate(path):
            frm, rel, to = edge
            nxt = prefix + (edge,)
            src = nodes[prefix]
            if j == len(path) - 1:
                evar = f"{tag}r{i}"
                if any_value:
                    b.edges.append((evar, f"{rel} (any value)"))
                    b.patterns.append(f"({src})-[{evar}:{rel}]->({tag}t{i}:{to})")
                    break
                param = f"{tag}{i}"
                b.params[param] = target["targetValue"]
                b.edges.append((evar, f"{rel} = {target['targetValue']}"))
                b.patterns.append(f"({src})-[{evar}:{rel}]->({tag}t{i}:{to} {{{NODE_PROPERTY[to]}: ${param}}})")
                break
            if nxt in nodes:  # this hop is shared with an earlier condition
                prefix = nxt
                continue
            dst = nodes.setdefault(nxt, fresh("c" if to in CARD_LABELS else "n"))
            if rel in _SYSTEM_RELS:
                lk = fresh("l")
                b.patterns.append(f"({src})-[{lk}:{rel}]->({dst}:{to})")
                if mode == "systems":
                    b.conds.append(valid_at(lk))
            elif rel in REFERENCE_RELATIONSHIPS:
                b.patterns.append(f"({src})-[:{rel}]->({dst}:{to})")
                used_by_system(dst, to)
                b.link_rels.add(rel)
            elif rel == "HAS_ACCESS":  # role -> a component
                b.patterns.append(f"({src})-[:HAS_ACCESS]->({dst}:Software_Component)")
                used_by_system(dst, "Software_Component")
            else:  # e.g. a user -> its role node
                b.patterns.append(f"({src})-[:{rel}]->({dst}:{to})")
            prefix = nxt
    return b


@dataclass
class RuleQueries:
    analysis_node: str
    mode: str
    violators: str
    applicable: str
    satisfying: str      # applicable elements that meet the rule (listed, with quotes, so a MET is explained)
    not_documented: str  # applicable elements silent on an attribute the rule is about
    silent_applies: str  # count of elements in scope silent on the applies_to attribute(s); "" without applies_to
    params: Dict[str, Any]
    blocks: Dict[str, Block]
    link_rels: Set[str]
    root: str
    root_conds: List[str]


def _root(analysis_node: str, mode: str, one_system: bool) -> Tuple[str, List[str]]:
    if analysis_node not in ANALYSIS_NODES[mode]:
        allowed = ", ".join(sorted(ANALYSIS_NODES[mode]))
        raise UnsupportedRule(f"a rule about {analysis_node} cannot be checked in {mode} mode (possible: {allowed})")
    conds = ["s.software_system_id = $system"] if mode == "systems" and one_system else []
    if mode == "catalog":
        return f"MATCH (a:{analysis_node})", conds
    if analysis_node == "Software_System":
        return "MATCH (s:Software_System)", conds
    return f"MATCH (s:Software_System)-[al:{SYSTEM_EDGE[analysis_node]}]->(a:{analysis_node})", [valid_at("al")] + conds


def _columns(analysis_node: str, mode: str) -> str:
    if analysis_node == "Software_System":
        return "s.software_system AS element, s.software_system AS system, s.software_system_id AS system_id"
    system = "s.software_system AS system, s.software_system_id AS system_id" if mode == "systems" else "null AS system, null AS system_id"
    return f"a.card_id AS element, {system}"


def build_rule_queries(rule: dict, mode: str = "systems", one_system: bool = False) -> RuleQueries:
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    analysis_node = rule["analysisNode"]
    root, root_conds = _root(analysis_node, mode, one_system)
    blocks = {name: build_block(analysis_node, rule[name], tag, mode) for name, tag in _TAGS if rule.get(name)}
    where = list(root_conds)
    if "applies_to" in blocks:
        where.append(blocks["applies_to"].exists())
    extra: List[Block] = []

    def silent(name: str, tag: str) -> str:
        """The block does not hold, each condition holds alone or has no value at all, and one has none."""
        parts_ok, parts_absent = [], []
        for i, target in enumerate(rule[name]):
            alone = build_block(analysis_node, [target], f"{tag}x{i}", mode)
            twin = build_block(analysis_node, [target], f"{tag}y{i}", mode, any_value=True)
            extra.extend([alone, twin])
            parts_ok.append(f"({alone.exists()} OR NOT {twin.exists()})")
            parts_absent.append(f"NOT {twin.exists()}")
        return f"(NOT {blocks[name].exists()} AND {' AND '.join(parts_ok)} AND ({' OR '.join(parts_absent)}))"

    obligations, silences = [], []
    if "must" in blocks:
        must_silent = silent("must", "mu")
        obligations.append(f"(NOT {blocks['must'].exists()} AND NOT {must_silent})")
        silences.append(must_silent)
    if "must_not" in blocks:
        obligations.append(blocks["must_not"].exists())
        silences.append(silent("must_not", "mn"))
        # evidence for an element that meets a must_not rule: the values it does state for that attribute
        blocks["documented"] = build_block(analysis_node, rule["must_not"], "mnd", mode, any_value=True)
    violation = "(" + (" OR ".join(obligations) or "false") + ")"
    not_documented_cond = f"NOT {violation} AND (" + (" OR ".join(silences) or "false") + ")"
    keys = "s" if analysis_node == "Software_System" else ("s, a" if mode == "systems" else "a")
    violators = (f"{root} WHERE {' AND '.join(where + [violation])} "
                 f"RETURN DISTINCT {_columns(analysis_node, mode)} ORDER BY element, system")
    applicable = f"{root}{' WHERE ' + ' AND '.join(where) if where else ''} WITH DISTINCT {keys} RETURN count(*) AS n"
    satisfying = (f"{root} WHERE {' AND '.join(where + ['NOT ' + violation, 'NOT (' + not_documented_cond + ')'])} "
                  f"RETURN DISTINCT {_columns(analysis_node, mode)}, true AS satisfies ORDER BY element, system")
    not_documented = (f"{root} WHERE {' AND '.join(where + [not_documented_cond])} "
                      f"RETURN DISTINCT {_columns(analysis_node, mode)}, true AS undocumented ORDER BY element, system")
    silent_applies = ""
    if "applies_to" in blocks:
        applies_twin = build_block(analysis_node, rule["applies_to"], "apd", mode, any_value=True)
        silent_applies = (f"{root} WHERE {' AND '.join(root_conds + ['NOT ' + applies_twin.exists()])} "
                          f"WITH DISTINCT {keys} RETURN count(*) AS silent")
    params: Dict[str, Any] = {}
    for b in list(blocks.values()) + extra:
        params.update(b.params)
    return RuleQueries(analysis_node, mode, violators, applicable, satisfying, not_documented, silent_applies, params, blocks,
                       set().union(*(b.link_rels for b in blocks.values())) if blocks else set(), root, root_conds)


def evidence_query(queries: RuleQueries, block_name: str) -> str:
    """Quotes behind one element's matches of a block (applies_to, must or must_not): the claim edge into
    each condition's attribute node. Parameters: $cid (the card) and, in systems mode, $sid."""
    block = queries.blocks[block_name]
    conds = list(queries.root_conds)
    if queries.analysis_node != "Software_System":
        conds.append("a.card_id = $cid")
    if queries.mode == "systems":
        conds.append("s.software_system_id = $sid")
    cols = ", ".join(f"{var}.quote AS q{i}" for i, (var, _) in enumerate(block.edges))
    return f"{queries.root} WHERE {' AND '.join(conds)} {block.match()} RETURN DISTINCT {cols}"

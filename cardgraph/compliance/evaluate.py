"""
Deterministic compliance check of a rule. No model is involved: cypher.py builds the
query from the rule and it runs read-only. Two modes (see cypher.py):

- "systems" at a moment D (optionally one system): what the systems use at D. A violator
  is one card in one system.
- "catalog": every card, no systems and no date.

- MET            no applicable element violates it and at least one meets it; elements silent
                 on the attribute are listed as not documented
- NOT_MET        at least one applicable element violates it; each violator comes with the
                 source quotes of the claims that made it applicable / violating
- NOT_DOCUMENTED elements are applicable, but every one is silent on the attribute the rule is
                 about (no value at all, or that section failed): silence decides nothing
- NO_MATCH       nothing the rule applies to was found (at that moment), so nothing was checked
                 (not reported as MET: "all of none" would read like a pass)
In systems mode the result also counts cards a system links to but not at D
(link not started yet / ended), and warns about references a system cannot resolve at D
(the referenced card is not used by that system then; the reference is ignored).
"""
import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from .. import vocabulary
from ..graph.schema import CARD_LABELS, NODE_PROPERTY, SYSTEM_EDGE
from .cypher import RuleQueries, build_rule_queries, evidence_query, valid_at
from .schema_graph import RULE_BLOCKS

Runner = Callable[..., List[Dict[str, Any]]]
_SYSTEM_RELS = sorted(SYSTEM_EDGE.values())


@dataclass
class Result:
    mode: str
    asof: Optional[str]
    status: str
    system_id: Optional[str] = None
    applicable: int = 0
    violators: List[Dict[str, Any]] = field(default_factory=list)
    satisfying: List[Dict[str, Any]] = field(default_factory=list)  # applicable elements that meet the rule, with quotes
    not_documented: List[Dict[str, Any]] = field(default_factory=list)  # applicable elements silent on the rule's attribute
    silent_on_applies_to: int = 0  # elements in scope that state nothing about the applies_to attribute(s)
    not_yet_valid: int = 0
    ended: int = 0
    warnings: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


_ABSENT = """
MATCH (s:Software_System)-[l:{rel}]->(v) {where}
WITH s, v, min(l.valid_from) AS first,
     sum(CASE WHEN l.valid_from <= datetime($asof) AND (l.valid_to IS NULL OR l.valid_to > datetime($asof)) THEN 1 ELSE 0 END) AS current
WHERE current = 0
RETURN sum(CASE WHEN first > datetime($asof) THEN 1 ELSE 0 END) AS not_yet, sum(CASE WHEN first <= datetime($asof) THEN 1 ELSE 0 END) AS ended
"""

def _stale_links(one_system: bool) -> str:
    """References from cards a system uses at $asof to a card that system does not use then."""
    where = " AND s.software_system_id = $system" if one_system else ""
    return (
        "MATCH (s:Software_System)-[l]->(v)-[x]->(t) "
        f"WHERE type(l) IN $sysrels AND type(x) IN $rels AND {valid_at('l')}{where} "
        "AND NOT EXISTS { MATCH (t)<-[l2]-(s) "
        f"WHERE type(l2) IN $sysrels AND {valid_at('l2')} }} "
        "RETURN DISTINCT v.card_id AS source, type(x) AS rel, t.card_id AS target, s.software_system AS system")


def _evidence(run: Runner, queries: RuleQueries, element: Dict[str, Any], params: Dict[str, Any],
              block_names: Tuple[str, ...]) -> List[Dict[str, str]]:
    """Quotes behind an element's matches of the given blocks: for a violator what made it applicable
    and what it must not have; for an element that meets the rule what made it applicable and what it has."""
    found, seen = [], set()
    for block_name in block_names:
        if block_name not in queries.blocks:
            continue
        block = queries.blocks[block_name]
        rows = run(evidence_query(queries, block_name), cid=element["element"], sid=element["system_id"], **params)
        for row in rows:
            for i, (_, description) in enumerate(block.edges):
                quote = row.get(f"q{i}")
                if quote and (block_name, description, quote) not in seen:
                    seen.add((block_name, description, quote))
                    found.append({"block": block_name, "condition": description, "quote": quote})
    return found


def _resolve_values(run: Runner, rule: dict):
    """Read each rule value against the graph's actual values (same similarity as card
    values), so wording drift does not silently become 'no match'. Returns (rule copy,
    notes for re-read values, warnings for values with no node at all)."""
    rule = copy.deepcopy(rule)
    cache: Dict[str, List[str]] = {}
    notes, warnings = [], []
    for block in RULE_BLOCKS:
        for target in rule.get(block) or []:
            label, value = target["targetNode"], target["targetValue"]
            if label not in cache:
                cache[label] = [r["v"] for r in run(f"MATCH (n:{label}) RETURN n.{NODE_PROPERTY[label]} AS v") if r["v"]]
            match = vocabulary.best_match(value, cache[label])
            if match is None:
                warnings.append(f"{label} value '{value}' does not exist in the graph (nothing can match it)")
            elif match != value:
                target["targetValue"] = match
                notes.append(f"{label} value '{value}' read as '{match}'")
    return rule, notes, warnings


def evaluate_rule(run: Runner, rule: dict, mode: str = "systems", asof: Optional[str] = None,
                  system_id: Optional[str] = None) -> Result:
    """Check a rule: in systems mode against what the systems (or one system) use at `asof`;
    in catalog mode against every card. Raises cypher.UnsupportedRule when the rule's
    analysis element cannot be checked in that mode."""
    if mode == "systems" and not asof:
        raise ValueError("systems mode needs a moment (asof)")
    rule, notes, value_warnings = _resolve_values(run, rule)
    queries = build_rule_queries(rule, mode, one_system=bool(system_id))
    params = {**queries.params, **({"asof": asof} if mode == "systems" else {}), **({"system": system_id} if system_id else {})}
    result = Result(mode, asof if mode == "systems" else None, "MET", system_id, notes=notes, warnings=value_warnings)
    result.applicable = run(queries.applicable, **params)[0]["n"]
    for v in run(queries.violators, **params):
        result.violators.append({**v, "evidence": _evidence(run, queries, v, params, ("applies_to", "must_not"))})
    for e in run(queries.satisfying, **params):
        e = {k: e[k] for k in ("element", "system", "system_id")}
        result.satisfying.append({**e, "evidence": _evidence(run, queries, e, params, ("applies_to", "must", "documented"))})
    for e in run(queries.not_documented, **params):
        e = {k: e[k] for k in ("element", "system", "system_id")}
        result.not_documented.append({**e, "evidence": _evidence(run, queries, e, params, ("applies_to",))})
    if queries.silent_applies:
        result.silent_on_applies_to = run(queries.silent_applies, **params)[0]["silent"]
    if result.violators:
        result.status = "NOT_MET"
    elif result.satisfying:
        result.status = "MET"
    elif result.not_documented:
        result.status = "NOT_DOCUMENTED"
    elif result.applicable == 0:
        result.status = "NO_MATCH"
    if mode == "systems":
        where = "WHERE s.software_system_id = $system" if system_id else ""
        if queries.analysis_node in CARD_LABELS:
            counts = run(_ABSENT.format(rel=SYSTEM_EDGE[queries.analysis_node], where=where), **params)[0]
            result.not_yet_valid, result.ended = counts["not_yet"] or 0, counts["ended"] or 0
        if queries.link_rels:
            for link in run(_stale_links(bool(system_id)), sysrels=_SYSTEM_RELS, rels=sorted(queries.link_rels), **params):
                result.warnings.append(f"{link['source']} in {link['system']}: {link['rel']} -> {link['target']} is not used by "
                                       f"that system at {asof}; the reference is ignored")
    return result

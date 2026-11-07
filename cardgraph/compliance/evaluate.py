"""
Deterministic compliance check of a rule against the versioned graph, as of a moment.
No model is involved: cypher.py builds the query from the rule and it runs read-only.

- MET       at least one element is applicable and every applicable element satisfies the rule
- NOT_MET   at least one applicable element violates it; each violator comes with the
            source quotes of the claims that made it applicable / violating
- NO_MATCH  no element the rule applies to was valid at that moment, so nothing was checked
            (not reported as MET: "all of none" would read like a pass)
A card version is valid at D when valid_from <= D < valid_to (open end = valid). Cards
with no version valid at D do not take part; how many started later or already ended
is reported. A link from a valid version to a card with no version valid at D is
ignored by the verdict and listed as a warning.
"""
import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

from .. import vocabulary
from ..graph.schema import NODE_PROPERTY, VERSIONED_LABELS
from .cypher import RuleQueries, build_rule_queries, evidence_query, valid_at
from .schema_graph import RULE_BLOCKS

Runner = Callable[..., List[Dict[str, Any]]]


@dataclass
class Result:
    asof: str
    status: str
    applicable: int = 0
    violators: List[Dict[str, Any]] = field(default_factory=list)
    not_yet_valid: int = 0
    ended: int = 0
    warnings: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


_ABSENT = """
MATCH (a:{label})-[:HAS_VERSION]->(v:Card_Version)
WITH a, min(v.valid_from) AS first,
     sum(CASE WHEN v.valid_from <= datetime($asof) AND (v.valid_to IS NULL OR v.valid_to > datetime($asof)) THEN 1 ELSE 0 END) AS current
WHERE current = 0
RETURN sum(CASE WHEN first > datetime($asof) THEN 1 ELSE 0 END) AS not_yet, sum(CASE WHEN first <= datetime($asof) THEN 1 ELSE 0 END) AS ended
"""

_STALE_LINKS = f"""
MATCH (v:Card_Version)-[r]->(t)
WHERE type(r) IN $rels AND {valid_at('v')}
  AND NOT EXISTS {{ MATCH (t)-[:HAS_VERSION]->(tv:Card_Version) WHERE {valid_at('tv')} }}
RETURN v.version_id AS source, type(r) AS rel,
       coalesce(t.data_id, t.ai_model_id, t.software_component_id, t.software_user_id) AS target
"""


def _evidence(run: Runner, queries: RuleQueries, element: str, asof: str) -> List[Dict[str, str]]:
    found, seen = [], set()
    for block_name in ("applies_to", "must_not"):
        if block_name not in queries.blocks:
            continue
        block = queries.blocks[block_name]
        for row in run(evidence_query(queries, block_name), element=element, asof=asof, **queries.params):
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


def evaluate_rule(run: Runner, rule: dict, asof: str) -> Result:
    """Check a rule against the card versions valid at `asof` (ISO time)."""
    rule, notes, value_warnings = _resolve_values(run, rule)
    queries = build_rule_queries(rule)
    params = {"asof": asof, **queries.params}
    result = Result(asof, "MET", notes=notes, warnings=value_warnings)
    result.applicable = run(queries.applicable, **params)[0]["n"]
    for v in run(queries.violators, **params):
        result.violators.append({"element": v["element"], "version": v["version"],
                                 "evidence": _evidence(run, queries, v["element"], asof)})
    if result.violators:
        result.status = "NOT_MET"
    elif result.applicable == 0:
        result.status = "NO_MATCH"
    if queries.analysis_node in VERSIONED_LABELS:
        counts = run(_ABSENT.format(label=queries.analysis_node), asof=asof)[0]
        result.not_yet_valid, result.ended = counts["not_yet"] or 0, counts["ended"] or 0
    if queries.link_rels:
        for link in run(_STALE_LINKS, rels=sorted(queries.link_rels), asof=asof):
            result.warnings.append(f"{link['source']} -[{link['rel']}]-> {link['target']}: target has no version valid at {asof}; link ignored")
    return result

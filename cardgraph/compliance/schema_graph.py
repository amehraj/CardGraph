"""
What a compliance rule may contain, checked against the graph model (graph/schema.py).

A rule is {analysisNode, applies_to: [condition], must: [condition], must_not: [condition]}.
Every element of type analysisNode that matches all applies_to conditions (empty = every
element) is applicable; it violates the rule if it lacks a `must` condition or has a
`must_not` condition. Met means zero violators. A condition is
{targetNode, targetRelationship, targetProperty, targetValue}: an attribute (value node)
reached through targetRelationship somewhere on a path from analysisNode.
"""
from collections import deque
from typing import List, Optional, Tuple

from ..graph.schema import GRAPH_EDGES, KNOWN_RELATIONSHIPS, NODE_PROPERTY

ANALYSIS_NODES = sorted({frm for frm, _, _ in GRAPH_EDGES})
TARGET_NODES = sorted(NODE_PROPERTY.keys())  # conditions always end at a value node
RELATIONSHIPS = sorted(KNOWN_RELATIONSHIPS)
RULE_BLOCKS = ("applies_to", "must", "must_not")


def find_path(analysis_node: str, target_relationship: str, target_node: str) -> Optional[List[Tuple[str, str, str]]]:
    """Shortest list of edges (BFS) from analysis_node ending with the target_relationship edge into target_node."""
    queue = deque([(analysis_node, [])])
    visited = set()
    while queue:
        node, path = queue.popleft()
        for edge in GRAPH_EDGES:
            if edge == (node, target_relationship, target_node):
                return path + [edge]
        if node in visited:
            continue
        visited.add(node)
        for edge in GRAPH_EDGES:
            if edge[0] == node:
                queue.append((edge[2], path + [edge]))
    return None


def validate_target(analysis_node: str, target: dict) -> List[str]:
    target_node = target.get("targetNode", "")
    target_relationship = target.get("targetRelationship", "")
    if target_node not in TARGET_NODES:
        hint = ""
        if target_node in ANALYSIS_NODES or target_node in {to for _, _, to in GRAPH_EDGES}:
            reaching = sorted({rel for frm, rel, to in GRAPH_EDGES if to in TARGET_NODES and frm == target_node})
            hint = (f" -- {target_node} is an entity, not an attribute. Name the attribute being checked instead, "
                    f"reached through one of: {', '.join(reaching)}" if reaching else f" -- {target_node} is an entity, not an attribute")
        return [f"targetNode {target_node!r} is not an attribute node (allowed: {', '.join(TARGET_NODES)}){hint}"]
    if target_relationship not in KNOWN_RELATIONSHIPS:
        return [f"targetRelationship {target_relationship!r} is not a known relationship in the graph schema"]
    errors = []
    if find_path(analysis_node, target_relationship, target_node) is None:
        errors.append(f"no traversable path from analysisNode {analysis_node!r} to {target_node!r} via relationship {target_relationship!r}")
    if target.get("targetProperty", "") != NODE_PROPERTY[target_node]:
        errors.append(f"targetProperty {target.get('targetProperty')!r} does not match {target_node}'s known property {NODE_PROPERTY[target_node]!r}")
    if not target.get("targetValue", ""):
        errors.append("targetValue must not be empty")
    return errors


def validate_rule(rule: dict) -> List[str]:
    analysis_node = rule.get("analysisNode", "")
    if analysis_node not in ANALYSIS_NODES:
        return [f"analysisNode {analysis_node!r} is not a known node in the graph schema"]
    errors = []
    if not (rule.get("must") or rule.get("must_not")):
        errors.append("a rule needs at least one obligation: must or must_not")
    for block in RULE_BLOCKS:
        for i, target in enumerate(rule.get(block) or []):
            errors += [f"{block}[{i}]: {err}" for err in validate_target(analysis_node, target)]
    return errors


def describe_rule(rule: dict) -> str:
    """One-line readable rendering of a rule, shown to the user before it is evaluated."""
    def conds(block):
        return " AND ".join(f"{t['targetRelationship']} = '{t['targetValue']}'" for t in rule.get(block) or [])
    parts = [f"for every {rule['analysisNode']}"]
    if rule.get("applies_to"):
        parts.append(f"where {conds('applies_to')}")
    if rule.get("must"):
        parts.append(f"it must have {conds('must')}")
    if rule.get("must_not"):
        parts.append(f"it must not have {conds('must_not')}")
    return ", ".join(parts)

"""Prompt and tool schema for translating a compliance question into a rule (see schema_graph.py)."""
import json
from typing import Dict, List, Optional

from . import schema_graph

_TARGET_RULES = (
    "IMPORTANT: targetNode must always be an attribute/vocabulary node -- one that "
    "holds the specific value being filtered on (e.g. Severity, Use_Type, Domain, "
    "Software_User_Role_Type) -- never a structural entity node (Data, AI_Model, "
    "Software_System, Software_Component, Organization, Software_User). If the "
    "requirement mentions a structural entity's attribute (e.g. 'a dataset with high "
    "risk severity'), the targetNode is the attribute (Severity), reached from the "
    "entity via the relationship that leads to it (e.g. DATA_RISK_SEVERITY) -- not "
    "the entity itself. targetNode must be one of: "
    + ", ".join(f'"{n}"' for n in schema_graph.TARGET_NODES)
    + ".\n\n"
    "analysisNode, targetNode, targetRelationship, and targetProperty are always "
    "plain strings, never objects -- for example \"analysisNode\": \"Software_System\", "
    "not {\"type\": \"Software_System\"}.\n\n"
    "targetRelationship is the FINAL relationship on the path from analysisNode to "
    "targetNode -- it does not have to originate directly from analysisNode. The "
    "full multi-hop path is found automatically. For example, from "
    "analysisNode \"AI_Model\" to targetNode \"Severity\", the path is "
    "AI_Model -[TRAINED_ON]-> Data -[DATA_RISK_SEVERITY]-> Severity, so "
    "targetRelationship is \"DATA_RISK_SEVERITY\" (the edge into Severity), not "
    "\"TRAINED_ON\" (the first edge from AI_Model).\n\n"
    "Each attribute node's targetProperty name is fixed, always exactly: "
    + ", ".join(f"{node} -> \"{prop}\"" for node, prop in schema_graph.NODE_PROPERTY.items())
    + "."
)

def _t(node: str, rel: str, value: str) -> dict:
    return {"targetNode": node, "targetRelationship": rel, "targetProperty": schema_graph.NODE_PROPERTY[node], "targetValue": value}


_EXAMPLES = [
    ("Every dataset with critical risk severity must have encryption as a risk mitigation type.",
     {"analysisNode": "Data", "applies_to": [_t("Severity", "DATA_RISK_SEVERITY", "Critical")],
      "must": [_t("Mitigation_Type", "DATA_RISK_MITIGATION_TYPE", "Encryption")], "must_not": []}),
    ("No AI model with moderate risk severity may have advertising as an intended use domain.",
     {"analysisNode": "AI_Model", "applies_to": [_t("Severity", "AI_MODEL_RISK_SEVERITY", "Moderate")],
      "must": [], "must_not": [_t("Domain", "AI_MODEL_INTENDED_USE_DOMAIN", "Advertising")]}),
    ("Every software system must contain an AI model that has audit logging as a risk mitigation type.",
     {"analysisNode": "Software_System", "applies_to": [],
      "must": [_t("Mitigation_Type", "AI_MODEL_RISK_MITIGATION_TYPE", "Audit logging")], "must_not": []}),
    ("Every software system that has a dataset intended for marketing use must contain a software component with the Audit Export function.",
     {"analysisNode": "Software_System", "applies_to": [_t("Use_Type", "DATA_INTENDED_USE_TYPE", "Marketing")],
      "must": [_t("Function_Type", "HAS_FUNCTION", "Audit Export")], "must_not": []}),
    ("Every software user whose role is administrator must not also have the guest role.",
     {"analysisNode": "Software_User", "applies_to": [_t("Software_User_Role_Type", "SOFTWARE_USER_ROLE_TYPE_OF", "Administrator")],
      "must": [], "must_not": [_t("Software_User_Role_Type", "SOFTWARE_USER_ROLE_TYPE_OF", "Guest")]}),
]
_RULE_EXAMPLES = "\n".join(f"Requirement: {text}\nRule: {json.dumps(rule)}\n" for text, rule in _EXAMPLES)

RULE_SYSTEM_PROMPT = (
    "You translate a plain-language compliance requirement into a machine-interpretable "
    "RULE over a Neo4j knowledge graph of software systems, AI models, data, components, "
    "and users. A rule has an analysisNode (the type of element the requirement is about "
    "-- every element of that type is checked) and three lists of conditions:\n"
    "- applies_to: conditions an element must match for the rule to apply to it at all "
    "(the 'every X that ...' part). Leave it empty if the rule applies to every element "
    "of the analysisNode type.\n"
    "- must: conditions an applicable element must satisfy (the 'must have ...' part).\n"
    "- must_not: conditions an applicable element must NOT satisfy (the 'must not have ...' "
    "part).\n"
    "Put at least one condition in must or must_not. Conditions inside one list are all "
    "required together. Each condition has a targetNode (the node type whose property is "
    "checked), a targetRelationship (the relationship type that leads into targetNode), a "
    "targetProperty (the property on targetNode being compared), and a targetValue (the "
    "value the requirement asks for). Only use node types, relationship types, and "
    "properties that exist in the graph schema you are given -- never invent one.\n\n"
    "Rules of thumb:\n"
    "- 'No X may have Y' / 'X must not have Y' -> Y goes in must_not, X in applies_to.\n"
    "- When the requirement says an element 'must contain/have/use' something that is itself "
    "a related element (e.g. a system that must contain an AI model with property P), do not "
    "name that related element as a target: use the attribute P and the relationship into it; "
    "the path from the analysisNode is found automatically.\n"
    "- Write each targetValue in the requirement's own words: copy the words the requirement uses "
    "for that value, do not replace them with a longer or differently worded known value (the "
    "value is matched to the graph afterwards, and the user sees that match). Every word of a "
    "value must appear in the requirement. A value is ONE term (for example 'Monitoring and "
    "logging' is a single value, never two). Never put a relationship name in targetNode or a "
    "node name in targetRelationship.\n\n"
    + _TARGET_RULES
    + "\n\nAttribute nodes and the relationships that lead into them (relationship from node):\n"
    + "\n".join(
        f"{node}: " + ", ".join(f"{rel} (from {frm})" for frm, rel, to in schema_graph.GRAPH_EDGES if to == node)
        for node in schema_graph.TARGET_NODES
    )
    + "\n\nExamples (illustrative values):\n"
    + _RULE_EXAMPLES
)


def build_rule_user_prompt(requirement_text: str, known_values: Optional[Dict[str, List[str]]] = None) -> str:
    known = ""
    if known_values:
        known = (
            "Known values per attribute node (to see which attribute a value belongs to; write the "
            "targetValue itself in the requirement's words):\n"
            + "\n".join(f"{node}: " + "; ".join(values) for node, values in known_values.items() if values)
            + "\n\n"
        )
    return (
        "Graph schema (from, relationship, to):\n"
        + "\n".join(f"({frm}) -[{rel}]-> ({to})" for frm, rel, to in schema_graph.GRAPH_EDGES)
        + "\n\n" + known + "Compliance requirement:\n"
        f"{requirement_text}\n\n"
        "Produce the rule that lets the requirement be checked automatically."
    )


def _target_items_schema() -> dict:
    return {
        "type": "array",
        "items": {
            "type": "object",
            "required": ["targetNode", "targetRelationship", "targetProperty", "targetValue"],
            "additionalProperties": False,
            "properties": {
                "targetNode": {"type": "string", "enum": schema_graph.TARGET_NODES},
                "targetRelationship": {"type": "string", "enum": schema_graph.RELATIONSHIPS},
                "targetProperty": {"type": "string", "description": "the property on targetNode being compared"},
                "targetValue": {"type": "string", "description": "the value from the requirement to match"},
            },
        },
    }


def rule_tool_schema() -> dict:
    return {
        "type": "object",
        "required": ["analysisNode", "applies_to", "must", "must_not"],
        "additionalProperties": False,
        "properties": {
            "analysisNode": {"type": "string", "enum": schema_graph.ANALYSIS_NODES,
                             "description": "the type of element the requirement is about"},
            "applies_to": {**_target_items_schema(), "description": "conditions selecting the elements the rule applies to; empty = all"},
            "must": {**_target_items_schema(), "description": "conditions every applicable element must satisfy"},
            "must_not": {**_target_items_schema(), "description": "conditions no applicable element may satisfy"},
        },
    }

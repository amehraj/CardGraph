"""
The graph model (from the PROFES 2026 metadata-card graph, with ASSIGNED_DOCTOR
renamed ASSIGNED_USER). One source of truth for the store, the rule validator and
the Cypher builder.

The stored graph follows these logical edges directly: one node per card (element),
holding the card's text, name, aliases, C1/C2/C3; validity lives only on the system links:
  (element {card_id, ...})-[claim edge {quote}]->(value node)
  (element)-[reference edge {quote}]->(other element)        TRAINED_ON, ACCESS_*, ASSIGNED_USER
  (role)-[:HAS_ACCESS]->(component)
  (:Organization)-[:HAS_DEVELOPED_AI_MODEL | OWNS_DATA]->(element)
  (:Software_System)-[:HAS_AI_MODEL | HAS_DATA | HAS_SOFTWARE_COMPONENT | HAS_SOFTWARE_USER
                      {link_id, valid_from, valid_to}]->(element)     the only validity
  (:Organization)-[:HAS_DEVELOPED_SOFTWARE_SYSTEM]->(:Software_System)
"""
GRAPH_EDGES = [
    ("Organization", "HAS_DEVELOPED_AI_MODEL", "AI_Model"),
    ("Organization", "HAS_DEVELOPED_SOFTWARE_SYSTEM", "Software_System"),
    ("Organization", "OWNS_DATA", "Data"),
    ("Software_System", "HAS_DATA", "Data"),
    ("Software_System", "HAS_AI_MODEL", "AI_Model"),
    ("Software_System", "HAS_SOFTWARE_USER", "Software_User"),
    ("Software_System", "HAS_SOFTWARE_COMPONENT", "Software_Component"),
    ("Software_User", "SOFTWARE_USER_ROLE_TYPE_OF", "Software_User_Role_Type"),
    ("Software_User", "ASSIGNED_USER", "Software_User"),
    ("Software_User_Role_Type", "HAS_ACCESS", "Software_Component"),
    ("Software_Component", "HAS_FUNCTION", "Function_Type"),
    ("Software_Component", "ACCESS_AI_MODEL", "AI_Model"),
    ("Software_Component", "ACCESS_DATA", "Data"),
    ("AI_Model", "TRAINED_ON", "Data"),
    ("AI_Model", "AI_MODEL_INTENDED_USE_TYPE", "Use_Type"),
    ("AI_Model", "AI_MODEL_MISUSE_TYPE", "Use_Type"),
    ("AI_Model", "AI_MODEL_INTENDED_USE_DOMAIN", "Domain"),
    ("AI_Model", "AI_MODEL_MISUSE_DOMAIN", "Domain"),
    ("AI_Model", "AI_MODEL_INTENDED_USER", "User_Type"),
    ("AI_Model", "AI_MODEL_MISUSE_USER", "User_Type"),
    ("AI_Model", "AI_MODEL_BIAS_TYPE", "Bias_Type"),
    ("AI_Model", "AI_MODEL_RISK_MITIGATION_TYPE", "Mitigation_Type"),
    ("AI_Model", "AI_MODEL_BIAS_MITIGATION_TYPE", "Mitigation_Type"),
    ("AI_Model", "AI_MODEL_RISK_SEVERITY", "Severity"),
    ("AI_Model", "AI_MODEL_RISK_FACTOR", "Factor"),
    ("Data", "DATA_INTENDED_USE_TYPE", "Use_Type"),
    ("Data", "DATA_MISUSE_TYPE", "Use_Type"),
    ("Data", "DATA_INTENDED_USE_DOMAIN", "Domain"),
    ("Data", "DATA_MISUSE_DOMAIN", "Domain"),
    ("Data", "DATA_INTENDED_USER", "User_Type"),
    ("Data", "DATA_MISUSE_USER", "User_Type"),
    ("Data", "DATA_BIAS_TYPE", "Bias_Type"),
    ("Data", "DATA_BIAS_MITIGATION_TYPE", "Mitigation_Type"),
    ("Data", "DATA_RISK_MITIGATION_TYPE", "Mitigation_Type"),
    ("Data", "DATA_RISK_SEVERITY", "Severity"),
    ("Data", "DATA_RISK_FACTOR", "Factor"),
]
KNOWN_RELATIONSHIPS = {rel for _, rel, _ in GRAPH_EDGES}

# Value nodes and the property holding their value (one node per distinct value).
NODE_PROPERTY = {
    "Use_Type": "use_type",
    "Domain": "domain_name",
    "User_Type": "user_type",
    "Bias_Type": "bias_type",
    "Mitigation_Type": "mitigation_type",
    "Severity": "severity",
    "Factor": "factor",
    "Function_Type": "function_type",
    "Software_User_Role_Type": "software_user_role",
}

# Identity nodes and their id property.
ENTITY_ID_PROP = {
    "AI_Model": "ai_model_id",
    "Data": "data_id",
    "Software_Component": "software_component_id",
    "Software_User": "software_user_id",
    "Software_System": "software_system_id",
    "Organization": "organization_id",
}
# Card types: one node per card.
CARD_LABELS = ("AI_Model", "Data", "Software_Component", "Software_User")

# System link (dated, the only validity) and owning-organisation edge per card type.
SYSTEM_EDGE = {"AI_Model": "HAS_AI_MODEL", "Data": "HAS_DATA",
               "Software_Component": "HAS_SOFTWARE_COMPONENT", "Software_User": "HAS_SOFTWARE_USER"}
ORG_EDGE = {"AI_Model": "HAS_DEVELOPED_AI_MODEL", "Data": "OWNS_DATA"}

# Edges from one card to another card.
REFERENCE_RELATIONSHIPS = {"TRAINED_ON", "ACCESS_DATA", "ACCESS_AI_MODEL", "ASSIGNED_USER"}

# Extracted risk-profile field -> claim edge suffix (AI_MODEL_<suffix> / DATA_<suffix>) and value node.
RISK_PROFILE_EDGES = {
    "intended_use.use_types": ("INTENDED_USE_TYPE", "Use_Type"),
    "intended_use.domains": ("INTENDED_USE_DOMAIN", "Domain"),
    "intended_use.user_types": ("INTENDED_USER", "User_Type"),
    "misuse.use_types": ("MISUSE_TYPE", "Use_Type"),
    "misuse.domains": ("MISUSE_DOMAIN", "Domain"),
    "misuse.user_types": ("MISUSE_USER", "User_Type"),
    "bias.bias_types": ("BIAS_TYPE", "Bias_Type"),
    "bias.mitigation_types": ("BIAS_MITIGATION_TYPE", "Mitigation_Type"),
    "risk.severity": ("RISK_SEVERITY", "Severity"),
    "risk.factors": ("RISK_FACTOR", "Factor"),
    "risk.mitigation_types": ("RISK_MITIGATION_TYPE", "Mitigation_Type"),
}
EDGE_PREFIX = {"AI_Model": "AI_MODEL", "Data": "DATA"}

for _path, (_suffix, _target) in RISK_PROFILE_EDGES.items():
    for _prefix in EDGE_PREFIX.values():
        assert (f"{_prefix}_{_suffix}" in KNOWN_RELATIONSHIPS), f"unknown relationship {_prefix}_{_suffix}"

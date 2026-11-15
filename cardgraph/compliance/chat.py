"""
Backend of the compliance chat (no Streamlit here, so it can be tested directly).
A question is translated into a rule, shown to the user, and evaluated only after
they confirm it. The model never writes Cypher and never sees card text; every query
of the chat runs in a read transaction.
"""
from typing import Any, Callable, Dict, List, Optional

from .. import config
from ..graph.schema import NODE_PROPERTY
from .cypher import UnsupportedRule
from .evaluate import Result, evaluate_rule
from .translator import RegulatoryTranslationError, translate_rule_consistent

MAX_QUESTION_CHARS = 1000


def connect():
    from neo4j import GraphDatabase

    return GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USERNAME, config.NEO4J_PASSWORD))


def make_runner(driver) -> Callable[..., List[Dict[str, Any]]]:
    """A runner that can only read: every query runs in a read transaction."""
    def run(cypher: str, **params):
        with driver.session() as session:
            return session.execute_read(lambda tx: tx.run(cypher, **params).data())
    return run


def known_values(run, max_len: int = 60) -> Dict[str, List[str]]:
    """Term-shaped values currently in the graph, offered to the translator."""
    out = {}
    for label, prop in NODE_PROPERTY.items():
        rows = run(f"MATCH (n:{label}) RETURN n.{prop} AS v")
        out[label] = sorted({r["v"] for r in rows if r["v"] and len(r["v"]) <= max_len})
    return out


def propose_rule(question: str, values: Dict[str, List[str]], k: int = config.K_RUN_CONSISTENCY) -> dict:
    """Raises ValueError for unusable input (before any model call) and
    RegulatoryTranslationError when no trusted rule could be produced."""
    question = question.strip()
    if not question:
        raise ValueError("Write a question or requirement first.")
    if len(question) > MAX_QUESTION_CHARS:
        raise ValueError(f"Keep the question under {MAX_QUESTION_CHARS} characters.")
    return translate_rule_consistent(question, values, k)


def systems(run) -> List[Dict[str, str]]:
    """Every software system (id and name), for the system choice of the check."""
    return run("MATCH (s:Software_System) RETURN s.software_system_id AS system_id, s.software_system AS name ORDER BY name")


def check_rule(run, rule: dict, mode: str = "systems", asof: Optional[str] = None, system_id: Optional[str] = None) -> Result:
    """Raises UnsupportedRule when the rule's analysis element cannot be checked in that mode."""
    return evaluate_rule(run, rule, mode, asof, system_id)


def headline(r: Result) -> str:
    """Templated answer sentence; nothing is generated, so nothing can be invented."""
    silent = f"; {len(r.not_documented)} not documented" if r.not_documented else ""
    if r.status == "MET" and r.not_documented:
        return f"MET: {r.applicable - len(r.not_documented)} of {r.applicable} applicable element(s) satisfy the requirement{silent}."
    if r.status == "MET":
        return f"MET: all {r.applicable} applicable element(s) satisfy the requirement."
    if r.status == "NOT_DOCUMENTED":
        return (f"NOT DOCUMENTED: none of the {r.applicable} applicable element(s) states anything about what the "
                "requirement is about, so it cannot be decided.")
    if r.status == "NO_MATCH" and r.mode == "catalog":
        return "NO MATCH: no card is one the requirement applies to, so nothing was checked."
    if r.status == "NO_MATCH":
        return "NO MATCH: no card the requirement applies to was used by a system at that moment, so nothing was checked."
    return f"NOT MET: {len(r.violators)} of {r.applicable} applicable element(s) violate the requirement{silent}."


__all__ = ["RegulatoryTranslationError", "UnsupportedRule", "MAX_QUESTION_CHARS", "connect", "make_runner", "known_values",
           "systems", "propose_rule", "check_rule", "headline"]

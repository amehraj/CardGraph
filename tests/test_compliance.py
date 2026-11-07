"""Rules: validation, translation guards, deterministic Cypher over versions, the evaluator, the chat backend.
No Neo4j and no model: runners and the model call are replaced."""
import json
from unittest.mock import MagicMock

import pytest

from cardgraph.compliance import chat, schema_graph, translator
from cardgraph.compliance.cypher import build_rule_queries, evidence_query
from cardgraph.compliance.evaluate import Result, evaluate_rule
from cardgraph.graph.schema import GRAPH_EDGES, NODE_PROPERTY


def t(node, rel, value):
    return {"targetNode": node, "targetRelationship": rel, "targetProperty": NODE_PROPERTY[node], "targetValue": value}


HITL = t("Mitigation_Type", "AI_MODEL_RISK_MITIGATION_TYPE", "Human-in-the-loop controls")
HIGH_DATA = t("Severity", "DATA_RISK_SEVERITY", "High")
RULE = {"analysisNode": "AI_Model", "applies_to": [HIGH_DATA], "must": [HITL], "must_not": []}
TEXT = "Every AI model trained on a dataset with high risk severity must have human-in-the-loop controls."


def test_graph_model_uses_assigned_user():
    assert ("Software_User", "ASSIGNED_USER", "Software_User") in GRAPH_EDGES
    assert not any(rel == "ASSIGNED_DOCTOR" for _, rel, _ in GRAPH_EDGES)


# ---- validation ------------------------------------------------------------------

def test_find_path_returns_the_multi_hop_edges():
    assert schema_graph.find_path("AI_Model", "DATA_RISK_SEVERITY", "Severity") == [
        ("AI_Model", "TRAINED_ON", "Data"), ("Data", "DATA_RISK_SEVERITY", "Severity")]
    assert schema_graph.find_path("Software_System", "HAS_FUNCTION", "Bias_Type") is None


def test_valid_rule_passes_and_needs_an_obligation():
    assert schema_graph.validate_rule(RULE) == []
    assert "needs at least one obligation" in schema_graph.validate_rule({**RULE, "must": []})[0]


def test_entity_as_target_is_rejected_with_a_hint():
    errors = schema_graph.validate_rule({**RULE, "must": [{**HITL, "targetNode": "Data"}]})
    assert "is an entity, not an attribute" in errors[0]


def test_describe_rule_is_readable():
    assert schema_graph.describe_rule(RULE) == ("for every AI_Model, where DATA_RISK_SEVERITY = 'High', "
                                                "it must have AI_MODEL_RISK_MITIGATION_TYPE = 'Human-in-the-loop controls'")


# ---- translation guards ----------------------------------------------------------

def test_value_not_in_the_question_and_misuse_without_the_word_are_flagged():
    moderate = {**RULE, "applies_to": [t("Severity", "DATA_RISK_SEVERITY", "Moderate")]}
    assert translator.unsupported_values(moderate, TEXT)
    assert translator.unsupported_values(RULE, TEXT) == []
    misuse = {**RULE, "must": [t("Domain", "AI_MODEL_MISUSE_DOMAIN", "Healthcare")]}
    assert translator.unsupported_qualifiers(misuse, "intended use domain healthcare")
    assert translator.unsupported_qualifiers(misuse, "misuse domain healthcare") == []


def test_invalid_answer_is_retried_with_the_error(monkeypatch):
    bad = {**RULE, "must": [{**HITL, "targetRelationship": "HAS_FUNCTION"}]}
    answers, errors = [bad, RULE], []

    def fake(system, user, schema, tool_name=None, prior_error=None):
        errors.append(prior_error)
        return json.loads(json.dumps(answers.pop(0)))
    monkeypatch.setattr(translator, "extract_structured", fake)
    assert translator.translate_rule(TEXT, {}) == RULE
    assert errors[0] is None and errors[1]


def test_transient_failure_then_success_and_final_refusal(monkeypatch):
    calls = []

    def flaky(*a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("no tool call")
        return json.loads(json.dumps(RULE))
    monkeypatch.setattr(translator, "extract_structured", flaky)
    assert translator.translate_rule(TEXT, {}) == RULE
    monkeypatch.setattr(translator, "extract_structured", lambda *a, **k: {"analysisNode": "Nope"})
    with pytest.raises(translator.RegulatoryTranslationError):
        translator.translate_rule(TEXT, {})


def test_majority_must_agree(monkeypatch):
    other = {**RULE, "must": [t("Mitigation_Type", "AI_MODEL_RISK_MITIGATION_TYPE", "Usage restrictions")]}
    text = TEXT + " or usage restrictions"
    for answers, ok in (([RULE, RULE, other], True), ([RULE, other, {**RULE, "applies_to": []}], False)):
        queue = list(answers)
        monkeypatch.setattr(translator, "translate_rule", lambda q, v: queue.pop(0))
        if ok:
            assert translator.translate_rule_consistent(text, {}, 3) == RULE
        else:
            with pytest.raises(translator.RegulatoryTranslationError, match="disagree"):
                translator.translate_rule_consistent(text, {}, 3)


# ---- Cypher ----------------------------------------------------------------------

def test_cypher_goes_through_valid_versions_and_parameterises_values():
    q = build_rule_queries(RULE)
    c = q.violators
    assert "MATCH (a:AI_Model)-[:HAS_VERSION]->(av:Card_Version)" in c
    assert "(av)-[:TRAINED_ON]->(apn1:Data)" in c and "(apn1)-[:HAS_VERSION]->(apv1:Card_Version)" in c
    assert c.count("datetime($asof)") == 4 and "(NOT EXISTS {" in c
    assert "Human-in-the-loop" not in c and q.params == {"ap0": "High", "mu0": "Human-in-the-loop controls"}
    assert q.link_rels == {"TRAINED_ON"}


def test_cypher_for_role_access_goes_through_the_component_version():
    rule = {"analysisNode": "Software_User", "applies_to": [t("Software_User_Role_Type", "SOFTWARE_USER_ROLE_TYPE_OF", "Analyst")],
            "must": [], "must_not": [t("Function_Type", "HAS_FUNCTION", "Delete Record")]}
    q = build_rule_queries(rule)
    mn = q.blocks["must_not"].match()
    assert "-[:HAS_ACCESS]->(mnv" in mn and "-[:HAS_VERSION]->(mnv" in mn and "(mnv1)-[mnr0:HAS_FUNCTION]" in mn
    assert "RETURN DISTINCT mnr0.quote AS q0" in evidence_query(q, "must_not")


# ---- evaluator (fake read-only runner) ---------------------------------------------

class FakeRunner:
    def __init__(self, violators=(), graph=None, applicable=2):
        self.violators, self.graph, self.queries, self.applicable = list(violators), graph or {}, [], applicable

    def __call__(self, cypher, **params):
        self.queries.append((cypher, params))
        if cypher.startswith("MATCH (n:") and "RETURN n." in cypher:
            return [{"v": v} for v in self.graph.get(cypher.split("MATCH (n:")[1].split(")")[0], [])]
        if "count(DISTINCT a)" in cypher:
            return [{"n": self.applicable}]
        if "AS element" in cypher:
            return [{"element": e, "version": f"{e}@1"} for e in self.violators]
        if "AS q0" in cypher:
            return [{"q0": "the quote"}]
        if "AS not_yet" in cypher:
            return [{"not_yet": 1, "ended": 0}]
        return []


GRAPH = {"Severity": ["High"], "Mitigation_Type": ["Human-in-the-loop controls"]}
ASOF = "2026-11-07T23:59:59+00:00"


def test_met_and_not_met_with_evidence():
    met = evaluate_rule(FakeRunner(graph=GRAPH), RULE, ASOF)
    assert (met.status, met.applicable, met.not_yet_valid) == ("MET", 2, 1)
    runner = FakeRunner(["ai_model_x"], GRAPH)
    bad = evaluate_rule(runner, RULE, ASOF)
    assert bad.status == "NOT_MET" and bad.violators[0]["evidence"][0]["quote"] == "the quote"
    assert all(p["asof"] == ASOF for c, p in runner.queries if "$asof" in c)


def test_nothing_applicable_is_no_match_not_met():
    # "all of none" must not read as a pass
    r = evaluate_rule(FakeRunner(graph=GRAPH, applicable=0), RULE, ASOF)
    assert (r.status, r.applicable, r.violators, r.not_yet_valid) == ("NO_MATCH", 0, [], 1)
    assert chat.headline(r).startswith("NO MATCH: no card the requirement applies to was valid")


def test_rule_values_are_read_against_the_graph_and_missing_ones_warn():
    rule = {**RULE, "must": [t("Mitigation_Type", "AI_MODEL_RISK_MITIGATION_TYPE", "human-in-the-loop controls")]}
    r = evaluate_rule(FakeRunner(graph=GRAPH), rule, ASOF)
    assert r.notes == ["Mitigation_Type value 'human-in-the-loop controls' read as 'Human-in-the-loop controls'"]
    r = evaluate_rule(FakeRunner(graph={"Severity": ["High"], "Mitigation_Type": ["Security hardening"]}), RULE, ASOF)
    assert any("does not exist in the graph" in w for w in r.warnings)


# ---- chat backend ------------------------------------------------------------------

def test_runner_only_uses_read_transactions():
    driver, session = MagicMock(), MagicMock()
    driver.session.return_value.__enter__.return_value = session
    session.execute_read.side_effect = lambda fn: fn(MagicMock(**{"run.return_value.data.return_value": [{"x": 1}]}))
    assert chat.make_runner(driver)("MATCH (n) RETURN n", a=1) == [{"x": 1}]
    session.execute_read.assert_called_once()
    session.run.assert_not_called()
    session.execute_write.assert_not_called()


def test_known_values_keeps_only_term_shaped_values():
    rows = {"Severity": [{"v": "High"}, {"v": None}], "Mitigation_Type": [{"v": "Human-in-the-loop controls"}, {"v": "x" * 61}]}
    values = chat.known_values(lambda cypher: next((r for label, r in rows.items() if f"(n:{label})" in cypher), []))
    assert values["Severity"] == ["High"] and values["Mitigation_Type"] == ["Human-in-the-loop controls"]


@pytest.mark.parametrize("text", ["", "   ", "x" * (chat.MAX_QUESTION_CHARS + 1)])
def test_unusable_questions_are_rejected_before_any_model_call(text, monkeypatch):
    monkeypatch.setattr(chat, "translate_rule_consistent", lambda *a, **k: pytest.fail("model must not be called"))
    with pytest.raises(ValueError):
        chat.propose_rule(text, {})


def test_a_question_is_translated_with_the_graph_values(monkeypatch):
    seen = {}
    monkeypatch.setattr(chat, "translate_rule_consistent", lambda q, vals, k: seen.update(q=q, vals=vals, k=k) or {"analysisNode": "Data"})
    assert chat.propose_rule("  Is every dataset ok?  ", {"Severity": ["High"]}, k=3) == {"analysisNode": "Data"}
    assert seen == {"q": "Is every dataset ok?", "vals": {"Severity": ["High"]}, "k": 3}


def test_headlines_are_templated():
    assert chat.headline(Result("d", "MET", applicable=4)) == "MET: all 4 applicable element(s) satisfy the requirement."
    assert chat.headline(Result("d", "NOT_MET", applicable=4, violators=[{}, {}])) == "NOT MET: 2 of 4 applicable element(s) violate the requirement."

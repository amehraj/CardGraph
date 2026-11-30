"""Rules: validation, translation guards, deterministic Cypher over cards and system links, the evaluator, the chat backend.
No Neo4j and no model: runners and the model call are replaced."""
import json
from unittest.mock import MagicMock

import pytest

from cardgraph.compliance import chat, schema_graph, translator
from cardgraph.compliance.cypher import UnsupportedRule, build_rule_queries, evidence_query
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

def test_systems_mode_starts_from_links_valid_at_the_moment_and_stays_in_the_system():
    q = build_rule_queries(RULE, "systems")
    c = q.violators
    assert "MATCH (s:Software_System)-[al:HAS_AI_MODEL]->(a:AI_Model)" in c
    assert "al.valid_from <= datetime($asof)" in c
    # the dataset counts only when this same system uses it at $asof
    assert "(a)-[:TRAINED_ON]->(apc1:Data)" in c
    assert "EXISTS { MATCH (s)-[apl2:HAS_DATA]->(apc1) WHERE apl2.valid_from <= datetime($asof)" in c
    assert "(NOT EXISTS {" in c and "s.software_system AS system" in c
    assert "Human-in-the-loop" not in c
    assert q.params == {"ap0": "High", "mu0": "Human-in-the-loop controls", "mux00": "Human-in-the-loop controls"}
    assert q.link_rels == {"TRAINED_ON"} and "$system" not in c
    assert "s.software_system_id = $system" in build_rule_queries(RULE, "systems", one_system=True).violators
    assert "WITH DISTINCT s, a RETURN count(*)" in q.applicable


def test_catalog_mode_has_no_systems_and_no_dates():
    q = build_rule_queries(RULE, "catalog")
    c = q.violators
    assert c.startswith("MATCH (a:AI_Model) WHERE")
    assert "$asof" not in c and "Software_System" not in c and "null AS system" in c
    assert "(a)-[:TRAINED_ON]->(apc1:Data)" in c and "HAS_DATA" not in c
    assert "WITH DISTINCT a RETURN count(*)" in q.applicable


def test_role_access_goes_to_a_component_the_system_uses():
    rule = {"analysisNode": "Software_User", "applies_to": [t("Software_User_Role_Type", "SOFTWARE_USER_ROLE_TYPE_OF", "Analyst")],
            "must": [], "must_not": [t("Function_Type", "HAS_FUNCTION", "Delete Record")]}
    q = build_rule_queries(rule, "systems")
    mn = q.blocks["must_not"].match()
    assert "(a)-[:SOFTWARE_USER_ROLE_TYPE_OF]->(mnn1:Software_User_Role_Type)" in mn
    assert "(mnn1)-[:HAS_ACCESS]->(mnc2:Software_Component)" in mn and "MATCH (s)-[mnl3:HAS_SOFTWARE_COMPONENT]->(mnc2)" in mn
    assert "(mnc2)-[mnr0:HAS_FUNCTION]" in mn
    ev = evidence_query(q, "must_not")
    assert "RETURN DISTINCT mnr0.quote AS q0" in ev and "a.card_id = $cid" in ev and "$sid" in ev


def test_a_system_rule_goes_through_its_links():
    rule = {"analysisNode": "Software_System", "applies_to": [], "must": [HITL], "must_not": []}
    q = build_rule_queries(rule, "systems")
    assert q.violators.startswith("MATCH (s:Software_System) WHERE ((NOT EXISTS")
    assert "(s)-[mul2:HAS_AI_MODEL]->(muc1:AI_Model)" in q.violators and "mul2.valid_from <= datetime($asof)" in q.violators


def test_unsupported_analysis_elements_are_refused():
    with pytest.raises(UnsupportedRule, match="cannot be checked in catalog mode"):
        build_rule_queries({"analysisNode": "Software_System", "applies_to": [], "must": [HITL], "must_not": []}, "catalog")
    with pytest.raises(UnsupportedRule):
        build_rule_queries({"analysisNode": "Organization", "applies_to": [], "must": [HITL], "must_not": []}, "systems")


# ---- evaluator (fake read-only runner) ---------------------------------------------

class FakeRunner:
    def __init__(self, violators=(), graph=None, applicable=2, satisfying=(), not_documented=()):
        self.violators, self.graph, self.queries, self.applicable = list(violators), graph or {}, [], applicable
        self.satisfying, self.not_documented = list(satisfying), list(not_documented)
        self.silent = 0

    def __call__(self, cypher, **params):
        self.queries.append((cypher, params))
        if cypher.startswith("MATCH (n:") and "RETURN n." in cypher:
            return [{"v": v} for v in self.graph.get(cypher.split("MATCH (n:")[1].split(")")[0], [])]
        if "RETURN count(*) AS n" in cypher:
            return [{"n": self.applicable}]
        if "AS silent" in cypher:
            return [{"silent": self.silent}]
        if "AS undocumented" in cypher:
            return [{"element": e, "system": "Shop", "system_id": "software_system_shop", "undocumented": True}
                    for e in self.not_documented]
        if "AS satisfies" in cypher:
            return [{"element": e, "system": "Shop", "system_id": "software_system_shop", "satisfies": True}
                    for e in self.satisfying]
        if "AS element" in cypher:
            return [{"element": e, "system": "Shop", "system_id": "software_system_shop"}
                    for e in self.violators]
        if "AS q0" in cypher:
            return [{"q0": "the quote"}]
        if "AS not_yet" in cypher:
            return [{"not_yet": 1, "ended": 0}]
        if "AS software_system_id" in cypher or "s.software_system AS name" in cypher:
            return [{"system_id": "software_system_shop", "name": "Shop"}]
        return []


GRAPH = {"Severity": ["High"], "Mitigation_Type": ["Human-in-the-loop controls"]}
ASOF = "2026-11-07T23:59:59+00:00"


def test_met_and_not_met_with_evidence_per_system():
    met = evaluate_rule(FakeRunner(graph=GRAPH), RULE, "systems", ASOF)
    assert (met.status, met.applicable, met.not_yet_valid) == ("MET", 2, 1)
    runner = FakeRunner(["hf_chronos_2"], GRAPH)
    bad = evaluate_rule(runner, RULE, "systems", ASOF, "software_system_shop")
    v = bad.violators[0]
    assert bad.status == "NOT_MET" and (v["element"], v["system"]) == ("hf_chronos_2", "Shop")
    assert v["evidence"][0]["quote"] == "the quote"
    assert all(p["asof"] == ASOF and p["system"] == "software_system_shop" for c, p in runner.queries if "$system" in c)
    evidence_call = next(p for c, p in runner.queries if "AS q0" in c)
    assert (evidence_call["cid"], evidence_call["sid"]) == ("hf_chronos_2", "software_system_shop")


def test_catalog_mode_needs_no_date():
    runner = FakeRunner(["hf_chronos_2"], GRAPH)
    r = evaluate_rule(runner, RULE, "catalog")
    assert (r.status, r.asof, r.not_yet_valid) == ("NOT_MET", None, 0)
    assert not any("$asof" in c for c, _ in runner.queries)
    with pytest.raises(ValueError, match="needs a moment"):
        evaluate_rule(runner, RULE, "systems")


def test_nothing_applicable_is_no_match_not_met():
    # "all of none" must not read as a pass
    r = evaluate_rule(FakeRunner(graph=GRAPH, applicable=0), RULE, "systems", ASOF)
    assert (r.status, r.applicable, r.violators, r.not_yet_valid) == ("NO_MATCH", 0, [], 1)
    assert chat.headline(r).startswith("NO MATCH: no card the requirement applies to was used by a system")
    c = evaluate_rule(FakeRunner(graph=GRAPH, applicable=0), RULE, "catalog")
    assert chat.headline(c).startswith("NO MATCH: no card is one")


def test_rule_values_are_read_against_the_graph_and_missing_ones_warn():
    rule = {**RULE, "must": [t("Mitigation_Type", "AI_MODEL_RISK_MITIGATION_TYPE", "human-in-the-loop controls")]}
    r = evaluate_rule(FakeRunner(graph=GRAPH), rule, "systems", ASOF)
    assert r.notes == ["Mitigation_Type value 'human-in-the-loop controls' read as 'Human-in-the-loop controls'"]
    r = evaluate_rule(FakeRunner(graph={"Severity": ["High"], "Mitigation_Type": ["Security hardening"]}), RULE, "systems", ASOF)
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
    assert chat.headline(Result("systems", "d", "MET", applicable=4)) == "MET: all 4 applicable element(s) satisfy the requirement."
    assert chat.headline(Result("systems", "d", "NOT_MET", applicable=4, violators=[{}, {}])) == "NOT MET: 2 of 4 applicable element(s) violate the requirement."


def test_systems_are_listed_for_the_choice():
    assert chat.systems(FakeRunner()) == [{"system_id": "software_system_shop", "name": "Shop"}]


def test_a_met_rule_lists_the_elements_that_meet_it_with_their_quotes():
    runner = FakeRunner(graph=GRAPH, applicable=1, satisfying=["kaggle_llama_3_2"])
    r = evaluate_rule(runner, RULE, "systems", ASOF)
    assert r.status == "MET" and [s["element"] for s in r.satisfying] == ["kaggle_llama_3_2"]
    assert r.satisfying[0]["system"] == "Shop" and r.satisfying[0]["evidence"][0]["quote"] == "the quote"
    q = build_rule_queries(RULE, "catalog")
    assert "AS satisfies" in q.satisfying and "WHERE" in q.satisfying and "NOT (" in q.satisfying
    assert any(p.get("cid") == "kaggle_llama_3_2" for c, p in runner.queries if "AS q0" in c)


def test_silence_is_not_documented_never_a_verdict():
    q = build_rule_queries({"analysisNode": "AI_Model", "applies_to": [], "must": [HITL], "must_not": [HITL]}, "catalog")
    doc = "(a)-[muy0r0:AI_MODEL_RISK_MITIGATION_TYPE]->(muy0t0:Mitigation_Type)"   # value-free twin of the must condition
    assert doc in q.violators and doc in q.not_documented and doc in q.satisfying
    assert "(a)-[mny0r0:AI_MODEL_RISK_MITIGATION_TYPE]->(mny0t0:Mitigation_Type)" in q.not_documented
    assert "AS undocumented" in q.not_documented and "$muy" not in q.violators     # the twin has no value parameter


def test_verdicts_with_not_documented_elements():
    met = evaluate_rule(FakeRunner(graph=GRAPH, applicable=3, satisfying=["llama"], not_documented=["chronos", "gemini"]),
                        RULE, "catalog")
    assert met.status == "MET" and [e["element"] for e in met.not_documented] == ["chronos", "gemini"]
    assert chat.headline(met) == "MET: 1 of 3 applicable element(s) satisfy the requirement; 2 not documented."
    silent = evaluate_rule(FakeRunner(graph=GRAPH, applicable=2, not_documented=["chronos", "gemini"]), RULE, "catalog")
    assert silent.status == "NOT_DOCUMENTED" and chat.headline(silent).startswith("NOT DOCUMENTED: none of the 2")
    bad = evaluate_rule(FakeRunner(["llama"], GRAPH, applicable=2, not_documented=["gemini"]), RULE, "catalog")
    assert bad.status == "NOT_MET" and chat.headline(bad) == "NOT MET: 1 of 2 applicable element(s) violate the requirement; 1 not documented."


DEV = t("User_Type", "AI_MODEL_INTENDED_USER", "Developer")


def test_each_must_condition_is_checked_alone_so_silence_on_one_cannot_hide_a_violation_of_another():
    q = build_rule_queries({"analysisNode": "AI_Model", "applies_to": [], "must": [DEV, HITL], "must_not": []}, "catalog")
    for i, rel in enumerate(["AI_MODEL_INTENDED_USER", "AI_MODEL_RISK_MITIGATION_TYPE"]):
        assert f"(a)-[mux{i}r0:{rel}]->" in q.violators          # the condition on its own, with its value
        assert f"(a)-[muy{i}r0:{rel}]->(muy{i}t0:" in q.violators  # its value-free twin
    assert q.params["mux00"] == "Developer" and q.params["mux10"] == "Human-in-the-loop controls"


def test_applies_to_silence_is_counted_and_must_not_meets_have_evidence():
    q = build_rule_queries(RULE, "catalog")
    assert "AS silent" in q.silent_applies and "NOT EXISTS" in q.silent_applies
    assert build_rule_queries({**RULE, "applies_to": []}, "catalog").silent_applies == ""
    mn = build_rule_queries({"analysisNode": "AI_Model", "applies_to": [], "must": [], "must_not": [HITL]}, "catalog")
    assert "documented" in mn.blocks and mn.blocks["documented"].edges[0][1] == "AI_MODEL_RISK_MITIGATION_TYPE (any value)"
    runner = FakeRunner(graph=GRAPH, applicable=1, satisfying=["chronos"])
    runner.silent = 2
    r = evaluate_rule(runner, RULE, "catalog")
    assert r.silent_on_applies_to == 2


def test_rule_prompt_asks_for_the_requirements_own_words_not_the_known_values():
    # The guard accepts only values stated in the requirement; the prompt must not push longer known values
    # (seen 2026-11-30: 11 of 27 translations refused for "presence of personally identifiable information (PII)").
    from cardgraph.compliance import prompts
    user = prompts.build_rule_user_prompt("Every dataset with PII ...", {"Factor": ["presence of personally identifiable information (PII)"]})
    assert "requirement's own words" in prompts.RULE_SYSTEM_PROMPT
    assert "use these exact strings" not in user and "in the requirement's words" in user

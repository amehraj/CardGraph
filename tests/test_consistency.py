"""C1 validation against reference + graph values, the C3 majority vote, and the stored metrics."""
from cardgraph.consistency import arbiter
from cardgraph.consistency.metrics import card_metrics
from cardgraph.consistency.validator import check
from cardgraph.extraction.extractor import Claim, ExtractionResult
from cardgraph.provenance import FieldProvenance, Span


def values(severity=None, mitigations=(), use_types=()):
    return {"intended_use": {"use_types": list(use_types), "domains": [], "user_types": []},
            "misuse": {"use_types": [], "domains": [], "user_types": []},
            "bias": {"bias_types": [], "mitigation_types": []},
            "risk": {"severity": severity, "factors": [], "mitigation_types": list(mitigations)}}


def test_reference_values_are_valid():
    report = check(values("High", ["Human-in-the-loop controls"]), "AI_Model", {})
    assert report.valid and report.new_terms == []


def test_closed_value_outside_reference_is_invalid_until_it_is_in_the_graph():
    first = check(values("Very Low"), "AI_Model", {})
    assert not first.valid and first.new_terms == [("risk.severity", "Very Low")]
    later = check(values("Very Low"), "AI_Model", {"Severity": ["Very Low"]})
    assert later.valid and later.new_terms == []


def test_new_open_value_is_valid_but_reported():
    report = check(values(use_types=["Weather nowcasting"]), "Data", {})
    assert report.valid and report.new_terms == [("intended_use.use_types", "Weather nowcasting")]


def test_component_and_user_shapes():
    assert check({"functions": ["Use AI Model"], "access_roles": ["Analyst"],
                  "accesses": [{"reference": "x", "element_type": "Data"}]}, "Software_Component", {}).valid
    assert not check({"functions": [], "access_roles": [], "accesses": [{"reference": "x", "element_type": "Car"}]},
                     "Software_Component", {}).valid
    assert check({"roles": ["Analyst"], "assigned_user": None}, "Software_User", {}).valid


def _result(sev, claims=()):
    return ExtractionResult("AI_Model", "d", "run", "m", "v1", values(sev), {"risk": FieldProvenance("risk", "DOCUMENTED")},
                            claims=list(claims))


def test_majority_vote_and_flagging():
    runs = iter([_result("High", [Claim("risk.severity", "High", "q1", 0, 2)]), _result("High"), _result("Low")])
    result, report = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert result.values["risk"]["severity"] == "High"
    assert report.field_agreement["risk.severity"] == 2 / 3 and report.flagged_fields == []
    assert report.exact_agreement_rate < 1.0
    assert [c.quote for c in result.claims] == ["q1"]


def test_disagreement_below_threshold_is_flagged():
    runs = iter([_result("High"), _result("Low"), _result("Critical")])
    _, report = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert "risk.severity" in report.flagged_fields


def test_card_metrics():
    r = ExtractionResult("AI_Model", "d", "run", "m", "v1", values("High"),
                         {"risk": FieldProvenance("risk", "DOCUMENTED", [Span("d", 0, 1, "x")]), "bias": FieldProvenance("bias", "NOT_DOCUMENTED")},
                         unsupported_items=[object()])
    m = card_metrics(r, check(values("High"), "AI_Model", {}), None)
    assert (m["c1_valid"], m["c2_claims"], m["c2_unsupported"], m["c2_unsupported_rate"], m["c2_documented_fields"]) == (True, 1, 1, 0.5, 0.5)
    assert m["c3_agreement"] is None and m["c1_new_terms"] == []

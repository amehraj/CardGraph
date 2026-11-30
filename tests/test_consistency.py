"""C1 validation against reference + graph values, the C3 majority vote, and the stored metrics."""
from cardgraph.consistency import arbiter
from cardgraph.consistency.metrics import card_metrics
from cardgraph.consistency.validator import check
from cardgraph.extraction.extractor import Claim, ExtractionResult, UnsupportedItem
from cardgraph.provenance import FieldProvenance, Span


def values(severity=None, mitigations=(), use_types=()):
    return {"intended_use": {"use_types": list(use_types), "domains": [], "user_types": []},
            "misuse": {"use_types": [], "domains": [], "user_types": []},
            "bias": {"bias_types": [], "mitigation_types": []},
            "risk": {"severity": severity, "factors": [], "mitigation_types": list(mitigations)}}


def test_reference_values_are_valid():
    report = check(values("High", ["Human-in-the-loop controls"]), "AI_Model", {})
    assert report.valid and report.new_terms == []


def test_a_new_value_is_valid_and_reported_until_it_is_in_the_graph():
    first = check(values("Very Low", ["Red teaming"]), "AI_Model", {})
    assert first.valid and first.new_terms == [("risk.severity", "Very Low"), ("risk.mitigation_types", "Red teaming")]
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


def test_c2_numbers_follow_the_vote_and_count_drops_of_every_run():
    first = _result("Low", [Claim("risk.severity", "Low", "low", 0, 3)])
    first.provenance = {"risk": FieldProvenance("risk", "DOCUMENTED", [Span("d", 0, 3, "low")])}
    first.unsupported_items = [UnsupportedItem("bias.bias_types", "Gender", "x")]
    second = _result("High", [Claim("risk.severity", "High", "high", 4, 8)])
    second.unsupported_items = [UnsupportedItem("bias.bias_types", "Gender", "y"), UnsupportedItem("risk.factors", "Heat", "z")]
    runs = iter([first, second, _result("High", [Claim("risk.severity", "High", "high", 4, 8)])])
    result, _ = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert [s.quote for s in result.provenance["risk"].spans] == ["high"]
    assert result.provenance["bias"].status == "NOT_DOCUMENTED"
    assert sorted((u.field_path, u.claimed_value) for u in result.unsupported_items) == [("bias.bias_types", "Gender"),
                                                                                        ("risk.factors", "Heat")]
    m = card_metrics(result, check(result.values, "AI_Model", {}), None)
    assert (m["c2_claims"], m["c2_unsupported"]) == (1, 2)
    assert sorted(m["c2_unsupported_items"]) == ["bias.bias_types: Gender | quote: y", "risk.factors: Heat | quote: z"]


def test_disagreement_below_threshold_is_flagged():
    runs = iter([_result("High"), _result("Low"), _result("Critical")])
    _, report = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert "risk.severity" in report.flagged_fields


def test_card_metrics():
    r = ExtractionResult("AI_Model", "d", "run", "m", "v1", values("High"),
                         {"risk": FieldProvenance("risk", "DOCUMENTED", [Span("d", 0, 1, "x")]), "bias": FieldProvenance("bias", "NOT_DOCUMENTED")},
                         unsupported_items=[UnsupportedItem("risk.factors", "Heat", "z")])
    m = card_metrics(r, check(values("High"), "AI_Model", {}), None)
    assert (m["c1_valid"], m["c2_claims"], m["c2_unsupported"], m["c2_unsupported_rate"], m["c2_documented_fields"]) == (True, 1, 1, 0.5, 0.5)
    assert m["c3_agreement"] is None and m["c1_new_terms"] == []


def _component(functions, accesses):
    """accesses: [(reference, element_type, start)]"""
    spans = [Span("d", s, s + len(ref), ref) for ref, _t, s in accesses]
    return ExtractionResult(
        "Software_Component", "d", "run", "m", "v1",
        {"functions": list(functions), "access_roles": [],
         "accesses": [{"reference": ref, "element_type": t} for ref, t, _s in accesses]},
        {"functions": FieldProvenance("functions", "DOCUMENTED", [Span("d", 0, 1, f) for f in functions]),
         "access_roles": FieldProvenance("access_roles", "NOT_DOCUMENTED"),
         "accesses": FieldProvenance("accesses", "DOCUMENTED" if spans else "NOT_DOCUMENTED", spans)},
        claims=[Claim("functions", f, f, 0, 1) for f in functions])


def test_component_cards_are_voted_with_accesses_and_their_spans_kept_together():
    runs = iter([_component(["Use AI Model"], [("Chronos-2", "AI_Model", 5)]),
                 _component(["Use AI Model", "View Record"], [("the Chronos datasets", "Data", 9), ("Chronos-2", "AI_Model", 30)]),
                 _component(["View Record", "Use AI Model"], [("Chronos-2", "AI_Model", 30), ("the Chronos datasets", "Data", 9)])])
    result, report = arbiter.run_k_consistency("text", "Software_Component", "d", 3, extract_fn=lambda *a: next(runs))
    assert report.field_agreement == {"functions": 2 / 3, "access_roles": 1.0, "accesses": 2 / 3}
    assert result.values["functions"] == ["Use AI Model", "View Record"]
    accesses = result.values["accesses"]
    assert [a["reference"] for a in accesses] == ["the Chronos datasets", "Chronos-2"]
    assert [s.quote for s in result.provenance["accesses"].spans] == ["the Chronos datasets", "Chronos-2"]
    assert [c.value for c in result.claims] == ["Use AI Model", "View Record"]


def _user(assigned, start=0):
    span = [Span("d", start, start + len(assigned), assigned)] if assigned else []
    return ExtractionResult("Software_User", "d", "run", "m", "v1", {"roles": ["analyst"], "assigned_user": assigned},
                            {"roles": FieldProvenance("roles", "DOCUMENTED", [Span("d", 0, 7, "analyst")]),
                             "assigned_user": FieldProvenance("assigned_user", "DOCUMENTED" if span else "NOT_DOCUMENTED", span)},
                            claims=[Claim("roles", "analyst", "analyst", 0, 7)])


def test_user_cards_are_voted_on_roles_and_assigned_user():
    runs = iter([_user(None), _user("Analyst 2", 20), _user("Analyst 2", 20)])
    result, report = arbiter.run_k_consistency("text", "Software_User", "d", 3, extract_fn=lambda *a: next(runs))
    assert result.values["assigned_user"] == "Analyst 2" and report.field_agreement["assigned_user"] == 2 / 3
    assert result.provenance["assigned_user"].spans[0].quote == "Analyst 2"
    assert report.exact_agreement_rate == 0.5


def _failed_risk(reason="Error code: 429 - rate limit"):
    r = _result(None)
    r.failed_sections = {"risk": reason}
    return r


def test_a_run_whose_section_failed_is_left_out_of_that_sections_vote():
    runs = iter([_failed_risk(), _result("High", [Claim("risk.severity", "High", "high", 4, 8)]), _failed_risk()])
    result, report = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert result.values["risk"]["severity"] == "High"                 # two failed runs did not vote "nothing"
    assert report.field_agreement["risk.severity"] == 1 / 3 and "risk.severity" in report.flagged_fields
    assert result.failed_sections == {}
    assert report.run_failures == [(1, "risk", "Error code: 429 - rate limit"), (3, "risk", "Error code: 429 - rate limit")]
    assert report.field_agreement["bias.bias_types"] == 1.0             # other sections still use every run


def test_a_section_that_failed_in_every_run_is_a_failed_section():
    runs = iter([_failed_risk("a"), _failed_risk("b"), _failed_risk("c")])
    result, report = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert result.failed_sections == {"risk": "a"} and result.provenance["risk"].status == "NOT_DOCUMENTED"
    assert not any(p.startswith("risk.") for p in report.field_agreement) and len(report.run_failures) == 3
    m = card_metrics(result, check(result.values, "AI_Model", {}), report)
    assert m["c3_run_failures"] == ["run 1: risk: a", "run 2: risk: b", "run 3: risk: c"]
    assert m["failed_sections"] == ["risk: a"]


def test_a_failed_run_of_a_component_card_is_left_out_not_fatal():
    from cardgraph.extraction.extractor import ExtractionCallFailed
    good = lambda: _component(["Use AI Model"], [("Chronos-2", "AI_Model", 5)])     # noqa: E731
    outcomes = iter([good(), ExtractionCallFailed("Software_Component extraction failed: 429"), good()])

    def extract(*a):
        o = next(outcomes)
        if isinstance(o, Exception):
            raise o
        return o
    result, report = arbiter.run_k_consistency("text", "Software_Component", "d", 3, extract_fn=extract)
    assert result.values["functions"] == ["Use AI Model"] and report.field_agreement["functions"] == 2 / 3
    assert report.run_failures == [(2, "", "Software_Component extraction failed: 429")]


def test_a_card_fails_only_when_every_run_failed():
    import pytest
    from cardgraph.extraction.extractor import ExtractionCallFailed

    def extract(*a):
        raise ExtractionCallFailed("down")
    with pytest.raises(ExtractionCallFailed):
        arbiter.run_k_consistency("text", "Software_Component", "d", 3, extract_fn=extract)


def test_a_reason_that_looks_like_a_section_name_is_not_misread():
    odd = _result(None)
    odd.failed_sections = {"bias": "risk: upstream said no"}
    runs = iter([odd, _result(None), _result(None)])
    result, report = arbiter.run_k_consistency("text", "AI_Model", "d", 3, extract_fn=lambda *a: next(runs))
    assert report.run_failures == [(1, "bias", "risk: upstream said no")] and result.failed_sections == {}
    assert report.field_agreement["risk.severity"] == 1.0          # risk was not treated as failed

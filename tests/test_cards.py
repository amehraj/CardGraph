"""Adding cards and versions, value matching against the graph, links, validity (in-memory store, stubbed model)."""
import copy

import pytest

from cardgraph import cards
from cardgraph.cards import CardError, add_version, set_valid_to, status

from .fakes import EMPTY, FakeStore, quoted, stub_models

MODEL_TEXT = "Chronos-2 is a model for zero-shot forecasting. It was trained on the Chronos datasets. Risk is assessed as high."
DATA_TEXT = "Chronos datasets: time series used for training and evaluation."
T1, T2 = "2026-11-07T10:00:00+00:00", "2026-11-08T10:00:00+00:00"


def model_claims(use="Time series forecasting", severity="high"):
    def card(text, label, doc_id):
        values = copy.deepcopy(EMPTY)
        values["intended_use"]["use_types"] = [use]
        values["risk"]["severity"] = severity
        return values, [quoted(text, "intended_use.use_types", use, "zero-shot forecasting"),
                        quoted(text, "risk.severity", severity, "assessed as high")]
    return card


@pytest.fixture
def store():
    return FakeStore()


def test_first_version_is_valid_from_now_with_open_end_and_metrics(store, monkeypatch):
    stub_models(monkeypatch, identity={"element_name": "Chronos-2", "organization_name": "Amazon"}, card=model_claims())
    r = add_version(store, "AI_Model", "hf_chronos_2", "2026-10-06", MODEL_TEXT, now=T1, k=1)
    assert r.version_id == "ai_model_hf_chronos_2@2026-10-06"
    w = store.writes[0]
    assert (w.valid_from, w.close_version_id, w.organization, w.name) == (T1, None, "Amazon", "Chronos-2")
    assert w.aliases == ["chronos-2", "hf chronos 2"] and w.raw_text == MODEL_TEXT
    assert store.versions("ai_model_hf_chronos_2")[0]["valid_to"] is None
    assert r.metrics["c1_valid"] and r.metrics["c2_claims"] == 0 and "c3_agreement" in w.props
    edges = {(e.rel, e.target_key): e.props.get("quote") for e in w.edges}
    assert edges[("AI_MODEL_INTENDED_USE_TYPE", "Time series forecasting")] == "zero-shot forecasting"
    assert edges[("AI_MODEL_RISK_SEVERITY", "High")] == "assessed as high"          # reference spelling
    assert any("no data card" in x for x in r.warnings)


def test_new_version_closes_the_previous_one_at_its_start(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims())
    add_version(store, "AI_Model", "hf_chronos_2", "3.5", MODEL_TEXT, now=T1, k=1)
    add_version(store, "AI_Model", "hf_chronos_2", "3.7", MODEL_TEXT + " New text.", now=T2, k=1)
    v35, v37 = store.versions("ai_model_hf_chronos_2")
    assert (v35["label"], v35["valid_to"], v37["label"], v37["valid_to"]) == ("3.5", T2, "3.7", None)
    assert store.writes[1].close_version_id == "ai_model_hf_chronos_2@3.5"


@pytest.mark.parametrize("label, card_id, version, text, message", [
    ("AI_Model", "Bad Id", "1", "x", "card id"),
    ("AI_Model", "ok", "  ", "x", "version label is required"),
    ("AI_Model", "ok", "1", "   ", "text is empty"),
    ("Robot", "ok", "1", "x", "unknown card type"),
])
def test_invalid_requests_are_refused_before_any_model_call(store, monkeypatch, label, card_id, version, text, message):
    monkeypatch.setattr(cards, "extract_identity", lambda t: pytest.fail("model must not be called"))
    with pytest.raises(CardError, match=message):
        add_version(store, label, card_id, version, text)


def test_duplicate_label_and_type_change_are_refused(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims())
    add_version(store, "AI_Model", "m1", "1", MODEL_TEXT, now=T1, k=1)
    with pytest.raises(CardError, match="already has a version '1'"):
        add_version(store, "AI_Model", "m1", "1", "other text", k=1)
    with pytest.raises(CardError, match="already a card of type AI model"):
        add_version(store, "Data", "m1", "2", "other text", k=1)
    assert len(store.writes) == 1


def test_values_reuse_graph_values_before_becoming_new(store, monkeypatch):
    store.vocab = {"Use_Type": ["Time series forecasting"]}
    stub_models(monkeypatch, card=model_claims(use="time series forecasting"))
    r = add_version(store, "AI_Model", "m1", "1", MODEL_TEXT, now=T1, k=1)
    assert r.values["intended_use"]["use_types"] == ["Time series forecasting"]
    assert r.metrics["c1_new_terms"] == []
    assert ("AI_MODEL_INTENDED_USE_TYPE", "Time series forecasting") in {(e.rel, e.target_key) for e in store.writes[0].edges}


def test_a_new_value_is_kept_and_reported(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims(use="Weather nowcasting"))
    r = add_version(store, "AI_Model", "m1", "1", MODEL_TEXT, now=T1, k=1)
    assert r.metrics["c1_new_terms"] == ["intended_use.use_types: Weather nowcasting"]
    assert "Weather nowcasting" in store.vocab["Use_Type"]


def test_model_links_to_the_one_data_card_its_text_names(store, monkeypatch):
    stub_models(monkeypatch, identity={"element_name": "Chronos datasets"})
    add_version(store, "Data", "hf_chronos_datasets", "1", DATA_TEXT, now=T1, k=1)
    stub_models(monkeypatch, card=model_claims())
    r = add_version(store, "AI_Model", "hf_chronos_2", "1", MODEL_TEXT, now=T2, k=1)
    trained = [e for e in store.writes[1].edges if e.rel == "TRAINED_ON"]
    assert [(e.target_key, e.to_element, e.props["quote"]) for e in trained] == [("data_hf_chronos_datasets", True, "Chronos datasets")]
    assert not any("TRAINED_ON" in w for w in r.warnings)


def test_component_links_resolve_by_name_and_unknown_names_warn(store, monkeypatch):
    stub_models(monkeypatch, identity={"element_name": "Chronos datasets"})
    add_version(store, "Data", "hf_chronos_datasets", "1", DATA_TEXT, now=T1, k=1)
    text = "It runs the use ai model step for the analyst role. It reads the Chronos datasets and the Sales Ledger."

    def component(_):
        return ({"functions": ["Use AI Model"], "access_roles": ["Analyst"],
                 "accesses": [{"reference": "the Chronos datasets", "element_type": "Data"},
                              {"reference": "the Sales Ledger", "element_type": "Data"}]},
                ["the Chronos datasets", "the Sales Ledger"])
    stub_models(monkeypatch, component=component)
    r = add_version(store, "Software_Component", "forecaster", "v1", text, now=T2)
    edges = store.writes[1].edges
    assert ("ACCESS_DATA", "data_hf_chronos_datasets") in {(e.rel, e.target_key) for e in edges}
    assert [e for e in edges if e.rel == "HAS_ACCESS"][0].incoming
    assert r.warnings == ["'the Sales Ledger' matches no Data card in the graph; no link"]


def test_assigned_user_links_to_another_user(store, monkeypatch):
    stub_models(monkeypatch, identity={"element_name": "Analyst 2"})
    add_version(store, "Software_User", "analyst_2", "v1", "Analyst 2 has the analyst role.", now=T1)
    stub_models(monkeypatch, user=lambda t: ({"roles": ["Analyst"], "assigned_user": "Analyst 2"}, "reports to Analyst 2"))
    add_version(store, "Software_User", "analyst_1", "v1", "Analyst 1 reports to Analyst 2.", now=T2)
    assigned = [e for e in store.writes[1].edges if e.rel == "ASSIGNED_USER"]
    assert [(e.target_key, e.props["quote"]) for e in assigned] == [("software_user_analyst_2", "reports to Analyst 2")]


def test_extraction_failure_writes_nothing(store, monkeypatch):
    stub_models(monkeypatch)
    monkeypatch.setattr(cards, "extract_identity", lambda t: (_ for _ in ()).throw(ConnectionError("refused")))
    with pytest.raises(CardError, match="nothing was written"):
        add_version(store, "AI_Model", "m1", "1", MODEL_TEXT)
    assert store.writes == []


def test_validity_end_can_be_set_and_cleared_on_the_latest_version(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims())
    add_version(store, "AI_Model", "m1", "1", MODEL_TEXT, now=T1, k=1)
    with pytest.raises(CardError, match="after the version's start"):
        set_valid_to(store, "m1", "2026-11-01T00:00:00+00:00")
    assert set_valid_to(store, "m1", "2026-12-31T23:59:59+00:00") == "ai_model_m1@1"
    assert store.versions("ai_model_m1")[0]["valid_to"] == "2026-12-31T23:59:59+00:00"
    set_valid_to(store, "m1", None)
    assert store.versions("ai_model_m1")[0]["valid_to"] is None
    with pytest.raises(CardError, match="no card"):
        set_valid_to(store, "nope", None)


def test_status():
    assert status(T1, None, T2) == "valid"
    assert status(T1, T2, "2026-11-09T00:00:00Z") == "ended"
    assert status(T1, T2, T1) == f"valid until {T2}"
    assert status(T2, None, T1) == "not yet valid"

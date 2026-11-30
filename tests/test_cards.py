"""Adding cards, duplicate refusal, value matching against the graph, references, removal (in-memory store, stubbed model)."""
import copy

import pytest

from cardgraph import cards, systems
from cardgraph.cards import CardError, add_card, delete_card
from cardgraph.extraction.extractor import UnsupportedItem

from .fakes import EMPTY, FakeStore, quoted, stub_models

MODEL_TEXT = "Chronos-2 is a model for zero-shot forecasting.\nIt was trained on the Chronos datasets.\nRisk is assessed as high."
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


def test_a_card_is_one_static_node_with_its_name_and_organisation(store, monkeypatch):
    stub_models(monkeypatch, identity={"element_name": "Chronos-2", "organization_name": "Amazon"}, card=model_claims())
    r = add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T1, k=1)
    assert r.element_id == "ai_model_hf_chronos_2"
    w = store.writes[0]
    assert (w.added_at, w.organization, w.name, w.aliases) == (T1, "Amazon", "Chronos-2", ["chronos-2", "hf chronos 2"])
    assert w.raw_text == MODEL_TEXT and r.metrics["c1_valid"] and "c3_agreement" in w.props
    assert not hasattr(w, "valid_from") and not hasattr(w, "version_label")
    edges = {(e.rel, e.target_key): e.props.get("quote") for e in w.edges}
    assert edges[("AI_MODEL_INTENDED_USE_TYPE", "Time series forecasting")] == "zero-shot forecasting"
    assert edges[("AI_MODEL_RISK_SEVERITY", "High")] == "assessed as high"          # reference spelling
    assert any("no data card" in x for x in r.warnings)


def test_identity_values_without_a_quote_are_not_written_and_count_as_unsupported(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims())
    dropped = [UnsupportedItem("identity.organization_name", "Amazon", "Developed by Amazon")]
    monkeypatch.setattr(cards, "extract_identity", lambda t: ({"element_name": "Chronos-2", "core_name": "", "organization_name": ""}, dropped))
    r = add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T1, k=1)
    assert store.writes[0].organization is None and r.metrics["c2_unsupported"] == 1
    assert any("no organisation" in x for x in r.warnings)


def test_a_written_card_adds_its_new_values_to_the_learned_file(store, monkeypatch):
    from cardgraph import vocabulary
    stub_models(monkeypatch, card=model_claims(use="Zero-shot forecasting"))
    r = add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T1, k=1)
    assert ("intended_use.use_types", "Zero-shot forecasting") in [tuple(t.split(": ", 1)) for t in r.metrics["c1_new_terms"]]
    assert vocabulary.learned_values("Use_Type") == ["Zero-shot forecasting"]
    assert vocabulary.learned_values("Severity") == []                       # 'High' is a reference value
    store2 = type(store)()                                                    # an empty graph: still known from the file
    r2 = add_card(store2, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T2, k=1)
    assert r2.metrics["c1_new_terms"] == []


def test_a_refused_or_failed_card_adds_nothing_to_the_learned_file(store, monkeypatch):
    from cardgraph import vocabulary
    from cardgraph.graph.store import StoreError
    stub_models(monkeypatch, card=model_claims(use="Zero-shot forecasting"))
    monkeypatch.setattr(store, "write_card", lambda w: (_ for _ in ()).throw(StoreError("a card with id 'x' already exists")))
    with pytest.raises(CardError):
        add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T1, k=1)
    assert not vocabulary.LEARNED_PATH.exists()


def test_a_failed_section_is_reported_as_a_warning(store, monkeypatch):
    def card(text, label, doc_id):
        return copy.deepcopy(EMPTY), []
    stub_models(monkeypatch, card=card)
    real = cards.extract_card_from_text

    def failing(text, label, doc_id):
        r = real(text, label, doc_id)
        r.failed_sections = {"risk": "Error code: 429 - rate limit"}
        return r
    monkeypatch.setattr(cards, "extract_card_from_text", failing)
    r = add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T1, k=1)
    assert "section failed, nothing was extracted for it (risk: Error code: 429 - rate limit)" in r.warnings
    assert r.metrics["failed_sections"] == ["risk: Error code: 429 - rate limit"]


def test_a_plain_single_word_alias_never_links_cards():
    index = {"hf_chronos_datasets": {"label": "Data", "card_id": "hf_chronos_datasets", "element_id": "data_hf_chronos_datasets",
                                     "aliases": ["chronos datasets", "datasets", "hf chronos datasets"]},
             "hf_chronos_2": {"label": "AI_Model", "card_id": "hf_chronos_2", "element_id": "ai_model_hf_chronos_2",
                              "aliases": ["chronos-2", "hf chronos 2"]}}
    assert cards.training_data("Llama 3.2 was pretrained on public datasets.", index)[0] is None
    assert cards.training_data("Chronos-2 was trained on the Chronos datasets.", index)[0]["card_id"] == "hf_chronos_datasets"
    assert cards.resolve_reference("our internal datasets", "Data", index) is None
    assert cards.resolve_reference("the Chronos-2 model", "AI_Model", index)["card_id"] == "hf_chronos_2"
    assert [a for a in ["datasets", "chronos", "chronos-2", "llama 3.2", "gemini robotics er 2"] if cards.distinctive(a)] == \
        ["chronos-2", "llama 3.2", "gemini robotics er 2"]


def test_a_reference_matches_a_name_written_with_other_punctuation_or_a_type_word():
    index = {"mg_gemini_robotics_er_2": {"label": "AI_Model", "card_id": "mg_gemini_robotics_er_2", "element_id": "g",
                                         "aliases": ["gemini robotics er 2", "mg gemini robotics er 2"]},
             "ngc_audio2emotion": {"label": "AI_Model", "card_id": "ngc_audio2emotion", "element_id": "a",
                                   "aliases": ["audio2emotion (a2e)", "ngc audio2emotion"]},
             "kaggle_perch": {"label": "AI_Model", "card_id": "kaggle_perch", "element_id": "p",
                              "aliases": ["kaggle perch", "perch (google/bird-vocalization-classifier)"]},
             "hf_fineweb": {"label": "Data", "card_id": "hf_fineweb", "element_id": "f", "aliases": ["fineweb", "hf fineweb"]}}
    assert cards.resolve_reference("Gemini Robotics-ER 2 model", "AI_Model", index)["card_id"] == "mg_gemini_robotics_er_2"
    assert cards.resolve_reference("Audio2Emotion model", "AI_Model", index)["card_id"] == "ngc_audio2emotion"
    assert cards.resolve_reference("the Perch model", "AI_Model", index)["card_id"] == "kaggle_perch"
    assert cards.resolve_reference("FineWeb dataset", "Data", index)["card_id"] == "hf_fineweb"
    assert cards.resolve_reference("our web dataset", "Data", index) is None
    assert cards.resolve_reference("the model", "AI_Model", index) is None


def test_a_run_that_failed_a_section_is_reported_and_left_out_of_the_vote(store, monkeypatch):
    from cardgraph.consistency import arbiter
    stub_models(monkeypatch, card=model_claims())
    fake = cards.extract_card_from_text
    calls = []

    def flaky(text, label, doc_id):
        r = fake(text, label, doc_id)
        calls.append(1)
        if len(calls) == 2:
            r.values["risk"] = {"severity": None, "factors": [], "mitigation_types": []}
            r.claims = [c for c in r.claims if not c.field_path.startswith("risk.")]
            r.failed_sections = {"risk": "Error code: 429"}
        return r
    monkeypatch.setattr(cards, "extract_card_from_text", flaky)
    monkeypatch.setattr(cards, "run_k_consistency", arbiter.run_k_consistency)
    r = add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T1, k=3)
    assert r.values["risk"]["severity"] == "High" and r.metrics["failed_sections"] == []
    assert "run 2 failed for risk and was left out of the vote (Error code: 429)" in r.warnings


@pytest.mark.parametrize("label, card_id, text, message", [
    ("AI_Model", "Bad Id", "x", "card id"),
    ("AI_Model", "ok", "   ", "text is empty"),
    ("Robot", "ok", "x", "unknown card type"),
])
def test_invalid_requests_are_refused_before_any_model_call(store, monkeypatch, label, card_id, text, message):
    monkeypatch.setattr(cards, "extract_identity", lambda t: pytest.fail("model must not be called"))
    with pytest.raises(CardError, match=message):
        add_card(store, label, card_id, text)


def test_a_duplicate_card_id_is_refused_before_any_model_call(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims())
    add_card(store, "AI_Model", "m1", MODEL_TEXT, now=T1, k=1)
    monkeypatch.setattr(cards, "extract_identity", lambda t: pytest.fail("model must not be called"))
    with pytest.raises(CardError, match="a card with id 'm1' already exists \\(AI model\\); nothing was added"):
        add_card(store, "AI_Model", "m1", "other text", k=1)
    with pytest.raises(CardError, match="already exists"):                  # unique across types too
        add_card(store, "Data", "m1", "other text", k=1)
    assert len(store.writes) == 1 and store.cards["m1"]["raw_text"] == MODEL_TEXT


def test_values_are_matched_against_learned_values_not_the_graph(store, monkeypatch):
    from cardgraph import vocabulary
    vocabulary.add_learned({"Use_Type": ["Time series forecasting"]})
    store.vocab = {"Use_Type": ["Weather nowcasting"]}            # a graph value is not a matching source
    stub_models(monkeypatch, card=model_claims(use="time series forecasting"))
    r = add_card(store, "AI_Model", "m1", MODEL_TEXT, now=T1, k=1)
    assert r.values["intended_use"]["use_types"] == ["Time series forecasting"] and r.metrics["c1_new_terms"] == []
    stub_models(monkeypatch, card=model_claims(use="weather nowcasting"))
    r2 = add_card(store, "AI_Model", "m2", MODEL_TEXT, now=T2, k=1)
    assert r2.values["intended_use"]["use_types"] == ["weather nowcasting"]  # not merged into the graph's spelling


def test_a_new_value_is_kept_and_reported(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims(use="Weather nowcasting"))
    r = add_card(store, "AI_Model", "m1", MODEL_TEXT, now=T1, k=1)
    assert r.metrics["c1_new_terms"] == ["intended_use.use_types: Weather nowcasting"]
    assert "Weather nowcasting" in store.vocab["Use_Type"]


# ---- references -------------------------------------------------------------------

def _add_data(store, monkeypatch, card_id="hf_chronos_datasets", text=DATA_TEXT):
    stub_models(monkeypatch, identity={"element_name": "Chronos datasets"})
    add_card(store, "Data", card_id, text, now=T1, k=1)


def test_reference_to_a_data_card(store, monkeypatch):
    _add_data(store, monkeypatch)
    stub_models(monkeypatch, card=model_claims())
    add_card(store, "AI_Model", "hf_chronos_2", MODEL_TEXT, now=T2, k=1)
    trained = [e for e in store.writes[1].edges if e.rel == "TRAINED_ON"]
    assert [(e.target_key, e.to_element, e.props["quote"]) for e in trained] == [("data_hf_chronos_datasets", True, "Chronos datasets")]


def test_component_and_user_cards_are_extracted_k_times(store, monkeypatch):
    from cardgraph.consistency import arbiter
    calls = []

    def component(_):
        calls.append(1)
        return {"functions": [], "access_roles": [], "accesses": []}, []
    stub_models(monkeypatch, component=component)
    monkeypatch.setattr(cards, "run_k_consistency", arbiter.run_k_consistency)
    r = add_card(store, "Software_Component", "svc", "A component.", now=T1, k=3)
    assert len(calls) == 3 and (r.metrics["c3_k"], r.metrics["c3_agreement"]) == (3, 1.0)


def test_component_and_user_references(store, monkeypatch):
    _add_data(store, monkeypatch)
    text = "It runs the use ai model step for the analyst role. It reads the Chronos datasets and the Sales Ledger."

    def component(_):
        return ({"functions": ["Use AI Model"], "access_roles": ["Analyst"],
                 "accesses": [{"reference": "the Chronos datasets", "element_type": "Data"},
                              {"reference": "the Sales Ledger", "element_type": "Data"}]},
                ["the Chronos datasets", "the Sales Ledger"])
    stub_models(monkeypatch, component=component)
    r = add_card(store, "Software_Component", "forecaster", text, now=T2)
    edges = store.writes[-1].edges
    assert ("ACCESS_DATA", "data_hf_chronos_datasets") in {(e.rel, e.target_key) for e in edges}
    assert [e for e in edges if e.rel == "HAS_ACCESS"][0].incoming
    assert r.warnings == ["'the Sales Ledger' matches no Data card in the graph; no link"]

    stub_models(monkeypatch, identity={"element_name": "Analyst 2"})
    add_card(store, "Software_User", "analyst_2", "Analyst 2 has the analyst role.", now=T1)
    stub_models(monkeypatch, user=lambda t: ({"roles": ["Analyst"], "assigned_user": "Analyst 2"}, "reports to Analyst 2"))
    add_card(store, "Software_User", "analyst_1", "Analyst 1 reports to Analyst 2.", now=T2)
    assigned = [e for e in store.writes[-1].edges if e.rel == "ASSIGNED_USER"]
    assert [(e.target_key, e.props["quote"]) for e in assigned] == [("software_user_analyst_2", "reports to Analyst 2")]


def test_extraction_failure_writes_nothing(store, monkeypatch):
    stub_models(monkeypatch)
    monkeypatch.setattr(cards, "extract_identity", lambda t: (_ for _ in ()).throw(ConnectionError("refused")))
    with pytest.raises(CardError, match="nothing was written"):
        add_card(store, "AI_Model", "m1", MODEL_TEXT)
    assert store.writes == []


# ---- removal ----------------------------------------------------------------------

def test_removal_is_refused_while_a_system_links_the_card(store, monkeypatch):
    stub_models(monkeypatch, card=model_claims())
    add_card(store, "AI_Model", "m1", MODEL_TEXT, now=T1, k=1)
    sid = systems.create_system(store, "Shop", "Northwind Retail")
    systems.add_link(store, sid, "m1", "2026-01-01")
    with pytest.raises(CardError, match="is linked by Shop; remove those system links first"):
        delete_card(store, "m1")
    systems.remove_link(store, sid, store.system_links(sid)[0]["link_id"])
    delete_card(store, "m1")
    assert store.card_index() == {} and any(e["action"] == "remove card" for e in store.audit())
    with pytest.raises(CardError, match="no card"):
        delete_card(store, "m1")

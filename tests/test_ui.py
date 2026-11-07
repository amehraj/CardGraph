"""
The Streamlit interface driven headlessly with Streamlit's AppTest (no browser, no Neo4j,
no model: the store, the runner and the model calls are replaced). Skipped without streamlit.
"""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
import streamlit as st  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from cardgraph.compliance import chat  # noqa: E402
from cardgraph.graph import store as store_module  # noqa: E402

from .fakes import FakeStore, stub_models  # noqa: E402
from .test_compliance import GRAPH, RULE, FakeRunner  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "cardgraph" / "ui" / "app.py")


@pytest.fixture
def app(monkeypatch):
    st.cache_resource.clear()
    fake = FakeStore()
    monkeypatch.setattr(store_module, "GraphStore", lambda: fake)
    stub_models(monkeypatch)
    runner = FakeRunner(["ai_model_x"], GRAPH)
    monkeypatch.setattr(chat, "connect", lambda: None)
    monkeypatch.setattr(chat, "make_runner", lambda driver: runner)
    monkeypatch.setattr(chat, "propose_rule", lambda q, values, k=3: RULE)
    at = AppTest.from_file(APP, default_timeout=20)
    at.fake, at.runner = fake, runner
    return at


def _button(at, label):
    return next(b for b in at.button if b.label == label)


def _add_card(at, card_id, label, text, card_type="Software user"):
    at.selectbox(key="new_type").set_value(card_type)
    at.text_input(key="new_id").input(card_id)
    at.text_input(key="new_label").input(label)
    at.text_area(key="new_text").input(text)
    _button(at, "Add card").click().run()


def test_empty_graph_then_add_a_card(app):
    app.run()
    assert not app.exception and "No cards in the graph yet" in app.info[0].value
    _add_card(app, "analyst_1", "v1", "Analyst 1 has the analyst role.")
    assert not app.exception
    assert app.success[0].value == "Added analyst_1 version v1."
    assert any("C1 schema valid: True" in t.value for t in app.text)
    assert app.dataframe[0].value["Card"].tolist() == ["analyst_1"]
    assert app.dataframe[0].value["Status"].tolist() == ["valid"]


def test_a_refused_card_shows_why(app):
    app.run()
    _add_card(app, "Bad Id", "v1", "text")
    assert "card id" in app.error[0].value and not app.fake.writes


def test_new_version_and_validity_controls(app):
    app.run()
    _add_card(app, "analyst_1", "v1", "Analyst 1 has the analyst role.")
    app.text_input(key="next_label").input("v2")
    app.text_area(key="next_text").input("Analyst 1 now has the admin role.")
    _button(app, "Add version").click().run()
    assert not app.exception and app.success[0].value == "Added analyst_1 version v2."
    assert app.dataframe[1].value["Version"].tolist() == ["v1", "v2"]
    assert app.dataframe[1].value["Valid to"].tolist()[0] != ""          # v1 ended when v2 started
    # regression: the selector once kept a stale copy of the row, so this caption still named v1
    assert any("latest version (v2): valid" in c.value for c in app.caption)

    _button(app, "End now").click().run()
    assert "software_user_analyst_1@v2 ends at" in app.success[0].value
    assert app.dataframe[0].value["Status"].tolist() == ["ended"]
    _button(app, "Clear the end date").click().run()
    assert "has no end date" in app.success[0].value and app.dataframe[0].value["Status"].tolist() == ["valid"]


def test_compliance_question_needs_confirmation_before_evaluation(app):
    app.run()
    app.sidebar.radio[0].set_value("Compliance check").run()
    app.chat_input[0].set_value("Does every AI model have oversight?").run()
    assert not app.exception and "for every AI_Model" in app.code[0].value
    assert not app.error and [b.label for b in app.button] == ["Evaluate this rule", "Discard"]
    app.button[0].click().run()
    assert "NOT MET: 1 of 2" in app.error[0].value and not app.button
    assert any("Source quotes for ai_model_x" in e.label for e in app.expander)


def test_a_picked_day_is_used_as_the_moment_of_the_check(app):
    app.run()
    app.sidebar.radio[0].set_value("Compliance check").run()
    app.sidebar.checkbox[0].uncheck().run()
    app.chat_input[0].set_value("Does every AI model have oversight?").run()
    app.button[0].click().run()
    asofs = [p["asof"] for _, p in app.runner.queries if "asof" in p]
    assert asofs and all(a.endswith("T23:59:59+00:00") for a in asofs)


def test_nothing_applicable_is_shown_as_no_match(app):
    app.runner.applicable = 0
    app.runner.violators = []
    app.run()
    app.sidebar.radio[0].set_value("Compliance check").run()
    app.chat_input[0].set_value("Does every AI model have oversight?").run()
    app.button[0].click().run()
    assert not app.success and not app.error
    assert app.info[0].value.startswith("NO MATCH")


def test_a_refused_translation_is_explained(app, monkeypatch):
    def refuse(q, values, k=3):
        raise chat.RegulatoryTranslationError("translations disagree (1/3 runs agree)")
    monkeypatch.setattr(chat, "propose_rule", refuse)
    app.run()
    app.sidebar.radio[0].set_value("Compliance check").run()
    app.chat_input[0].set_value("something vague").run()
    assert not app.exception and not app.button
    assert any("could not turn that into a rule I trust" in t.value for t in app.text)

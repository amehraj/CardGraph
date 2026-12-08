"""
The Streamlit interface driven headlessly with Streamlit's AppTest (no browser, no Neo4j,
no model: the store, the runner and the model calls are replaced). Skipped without streamlit.
"""
from datetime import date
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
    runner = FakeRunner(["hf_chronos_2"], GRAPH)
    monkeypatch.setattr(chat, "connect", lambda: None)
    monkeypatch.setattr(chat, "make_runner", lambda driver: runner)
    monkeypatch.setattr(chat, "propose_rule", lambda q, values, k=3: RULE)
    at = AppTest.from_file(APP, default_timeout=20)
    at.fake, at.runner = fake, runner
    return at


def _button(at, label):
    return next(b for b in at.button if b.label == label)


def _page(at, name):
    at.sidebar.radio[0].set_value(name).run()


def _add_card(at, card_id, text, card_type="Software user"):
    at.selectbox(key="new_type").set_value(card_type)
    at.text_input(key="new_id").input(card_id)
    at.text_area(key="new_text").input(text)
    _button(at, "Add card").click().run()


# ---- cards ----------------------------------------------------------------------

def test_empty_graph_then_add_a_card(app):
    app.run()
    assert not app.exception and "No cards in the graph yet" in app.info[0].value
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    assert not app.exception and app.success[0].value.startswith("Added analyst_1.")
    assert any("C1 schema valid: True" in t.value for t in app.text)
    table = app.dataframe[0].value
    assert table["Card"].tolist() == ["analyst_1"] and table["Used in systems"].tolist() == [0]
    assert "Version" not in table.columns and "Valid to" not in table.columns


def test_a_refused_card_shows_why(app):
    app.run()
    _add_card(app, "Bad Id", "text")
    assert "card id" in app.error[0].value and not app.fake.writes


def test_a_duplicate_card_id_is_refused(app):
    app.run()
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    _add_card(app, "analyst_1", "Analyst 1 now has the manager role.")
    assert "already exists" in app.error[0].value and len(app.fake.writes) == 1


def test_remove_a_card(app):
    app.run()
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    assert _button(app, "Remove this card").disabled                         # needs the confirmation first
    app.checkbox(key="confirm_remove").check().run()
    _button(app, "Remove this card").click().run()
    assert app.success[0].value == "Removed card analyst_1." and not app.fake.cards


# ---- systems ----------------------------------------------------------------------

def _create_system(app):
    _page(app, "Systems")
    app.text_input(key="new_system").input("Northwind Forecasting")
    app.text_input(key="new_system_org").input("Northwind Retail")
    _button(app, "Create system").click().run()


def test_dates_hidden_by_default_link_starts_now(app):
    app.run()
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    _create_system(app)
    assert not app.date_input and not any(e.label == "Change history" for e in app.expander)
    _button(app, "Add link").click().run()
    assert app.success[0].value == "Linked analyst_1."
    assert app.dataframe[0].value.columns.tolist() == ["Card", "Type"]
    assert [b.label for b in app.button if b.label in ("End now", "Set this end")] == []
    _button(app, "Add link").click().run()                                    # same card again
    assert app.error[0].value == "analyst_1 is already linked to this system."


def test_ended_links_are_not_shown_while_dates_are_hidden(app):
    app.run()
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    sid = app.fake.create_system("Shop", "Northwind Retail")
    app.fake.add_link(sid, "Software_User", "analyst_1", "2026-01-01T00:00:00+00:00", "2026-02-01T00:00:00+00:00", "now")
    _page(app, "Systems")
    assert app.info[0].value == "This system links to no card yet."


def test_check_has_no_day_while_dates_are_hidden(app):
    app.run()
    _page(app, "Compliance check")
    assert not app.sidebar.checkbox and not app.sidebar.date_input
    _ask(app)
    app.button[0].click().run()
    assert not any(c.value.startswith("as of") for c in app.caption)
    assert all(p["asof"] for c, p in app.runner.queries if "$asof" in c)  # checked at the current time


def test_create_a_system_link_end_reopen_and_history(app, monkeypatch):
    monkeypatch.setenv("CARDGRAPH_SHOW_DATES", "1")
    app.run()
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    _page(app, "Systems")
    app.text_input(key="new_system").input("Northwind Forecasting")
    app.text_input(key="new_system_org").input("Northwind Retail")
    _button(app, "Create system").click().run()
    assert not app.exception and app.success[0].value == "Created system Northwind Forecasting."

    app.date_input(key="link_from").set_value(date(2026, 3, 1))
    _button(app, "Add link").click().run()
    assert app.success[0].value == "Linked analyst_1."
    links = app.dataframe[0].value
    assert links["Card"].tolist() == ["analyst_1"] and links["Status"].tolist() == ["in use"]
    _button(app, "Add link").click().run()                                    # same card, overlapping period
    assert "periods must not overlap" in app.error[0].value

    _button(app, "End now").click().run()
    assert app.success[0].value.startswith("The link now ends at") and app.dataframe[0].value["Status"].tolist() == ["ended"]
    _button(app, "Clear the end (still in use)").click().run()
    assert app.dataframe[0].value["Status"].tolist() == ["in use"]
    history = app.dataframe[1].value
    assert history["Change"].tolist() == ["change link end", "change link end", "add link"]


def test_a_linked_card_cannot_be_removed(app):
    app.run()
    _add_card(app, "analyst_1", "Analyst 1 has the analyst role.")
    sid = app.fake.create_system("Shop", "Northwind Retail")
    app.fake.add_link(sid, "Software_User", "analyst_1", "2026-01-01T00:00:00+00:00", None, "now")
    app.run()
    app.checkbox(key="confirm_remove").check().run()
    _button(app, "Remove this card").click().run()
    assert "remove those system links first" in app.error[0].value


# ---- compliance check ---------------------------------------------------------------

def _ask(app):
    app.chat_input[0].set_value("Does every AI model have oversight?").run()


def test_question_needs_confirmation_and_violators_show_their_system(app):
    app.run()
    _page(app, "Compliance check")
    _ask(app)
    assert not app.exception and "for every AI_Model" in app.code[0].value
    assert not app.error and [b.label for b in app.button] == ["Evaluate this rule", "Discard"]
    app.button[0].click().run()
    assert "NOT MET: 1 of 2" in app.error[0].value and not app.button
    assert app.dataframe[0].value.to_dict("records") == [{"card": "hf_chronos_2", "system": "Shop"}]
    assert any("Source quotes for hf_chronos_2 in Shop" in e.label for e in app.expander)


def test_one_system_and_a_picked_day(app, monkeypatch):
    monkeypatch.setenv("CARDGRAPH_SHOW_DATES", "1")
    app.run()
    _page(app, "Compliance check")
    app.sidebar.selectbox(key="check_system").set_value("software_system_shop")
    app.sidebar.checkbox(key="use_now").uncheck().run()
    _ask(app)
    app.button[0].click().run()
    used = [p for c, p in app.runner.queries if "$asof" in c]
    assert used and all(p["asof"].endswith("T23:59:59+00:00") and p.get("system") == "software_system_shop" for p in used)


def test_catalog_mode_has_no_date_or_system(app):
    app.run()
    _page(app, "Compliance check")
    app.sidebar.radio(key="check_mode").set_value("Every card (catalog)").run()
    assert not app.sidebar.checkbox                                         # no time choice
    _ask(app)
    app.button[0].click().run()
    assert any(c.value == "every card (catalog)" for c in app.caption)
    assert not any("$asof" in c for c, _ in app.runner.queries)


def test_nothing_applicable_is_shown_as_no_match(app):
    app.runner.applicable, app.runner.violators = 0, []
    app.run()
    _page(app, "Compliance check")
    _ask(app)
    app.button[0].click().run()
    assert not app.success and not app.error and app.info[0].value.startswith("NO MATCH")


def test_refused_translation_and_unsupported_rule_are_explained(app, monkeypatch):
    def refuse(q, values, k=3):
        raise chat.RegulatoryTranslationError("translations disagree (1/3 runs agree)")
    monkeypatch.setattr(chat, "propose_rule", refuse)
    app.run()
    _page(app, "Compliance check")
    _ask(app)
    assert not app.exception and not app.button
    assert any("could not turn that into a rule I trust" in t.value for t in app.text)

    monkeypatch.setattr(chat, "propose_rule", lambda q, values, k=3: {**RULE, "analysisNode": "Organization"})
    _ask(app)
    app.button[0].click().run()
    assert any("I cannot check that rule here" in t.value for t in app.text)

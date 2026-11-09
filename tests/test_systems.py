"""Systems and their dated links to cards; overlap refusal; system files (in-memory store, stubbed model)."""
import json

import pytest

from cardgraph import systems
from cardgraph.cards import add_card
from cardgraph.systems import LinkError, link_status, to_iso

from .fakes import FakeStore, stub_models


@pytest.fixture
def store(monkeypatch):
    s = FakeStore()
    stub_models(monkeypatch)
    add_card(s, "AI_Model", "hf_chronos_2", "Chronos-2 card.", k=1)
    add_card(s, "AI_Model", "kaggle_llama_3_2", "Llama 3.2 card.", k=1)
    return s


def test_dates_are_days_in_utc_or_iso_times():
    assert to_iso("2026-03-01") == "2026-03-01T00:00:00+00:00"
    assert to_iso("2026-03-01T12:30:00Z") == "2026-03-01T12:30:00+00:00"
    assert to_iso(None) is None and to_iso("") is None
    with pytest.raises(LinkError, match="not a date"):
        to_iso("March")


def test_link_status():
    now = "2026-06-01T00:00:00+00:00"
    assert link_status("2026-01-01T00:00:00+00:00", None, now) == "in use"
    assert link_status("2026-01-01T00:00:00+00:00", "2026-09-01T00:00:00+00:00", now) == "in use until 2026-09-01T00:00:00+00:00"
    assert link_status("2026-01-01T00:00:00+00:00", "2026-03-01T00:00:00+00:00", now) == "ended"
    assert link_status("2026-07-01T00:00:00+00:00", None, now) == "starts 2026-07-01T00:00:00+00:00"


def test_link_checks(store):
    sid = systems.create_system(store, "Shop", "Northwind Retail")
    with pytest.raises(LinkError, match="already exists"):
        systems.create_system(store, "shop", "Other")
    with pytest.raises(LinkError, match="no card"):
        systems.add_link(store, sid, "missing", "2026-01-01")
    with pytest.raises(LinkError, match="after the start"):
        systems.add_link(store, sid, "hf_chronos_2", "2026-05-01", "2026-04-01")
    with pytest.raises(LinkError, match="needs a start"):
        systems.add_link(store, sid, "hf_chronos_2", "")


def test_periods_of_one_card_in_one_system_must_not_overlap(store):
    sid = systems.create_system(store, "Shop", "Northwind Retail")
    other = systems.create_system(store, "Assistant", "Northwind Retail")
    first = systems.add_link(store, sid, "hf_chronos_2", "2026-01-01", "2026-06-01")
    systems.add_link(store, sid, "hf_chronos_2", "2026-06-01")                    # touching end and start: allowed
    systems.add_link(store, sid, "kaggle_llama_3_2", "2026-03-01")                # another card: allowed
    systems.add_link(store, other, "hf_chronos_2", "2026-03-01")                  # another system: allowed
    for start, end in (("2026-05-01", "2026-07-01"), ("2025-01-01", None), ("2026-02-01", "2026-03-01")):
        with pytest.raises(LinkError, match="periods must not overlap"):
            systems.add_link(store, sid, "hf_chronos_2", start, end)
    with pytest.raises(LinkError, match="periods must not overlap"):             # an end change must not create one
        systems.set_link_end(store, sid, first, None)
    assert len(store.links) == 4


def test_end_reopen_and_remove_are_audited(store):
    sid = systems.create_system(store, "Shop", "Northwind Retail")
    link_id = systems.add_link(store, sid, "hf_chronos_2", "2026-01-01")
    systems.set_link_end(store, sid, link_id, "2026-06-01")
    assert store.system_links(sid)[0]["valid_to"] == "2026-06-01T00:00:00+00:00"
    with pytest.raises(LinkError, match="after the start"):
        systems.set_link_end(store, sid, link_id, "2025-12-01")
    systems.set_link_end(store, sid, link_id, None)
    assert store.system_links(sid)[0]["valid_to"] is None
    systems.remove_link(store, sid, link_id)
    assert store.system_links(sid) == []
    assert [e["action"] for e in store.audit(sid)] == ["remove link", "change link end", "change link end", "add link"]
    with pytest.raises(LinkError, match="no such link"):
        systems.remove_link(store, sid, link_id)


def _file(tmp_path, links, name="northwind_forecasting.json"):
    path = tmp_path / name
    path.write_text(json.dumps({"system": "Northwind Forecasting", "organization": "Northwind Retail", "links": links}))
    return path


def test_system_file_adds_updates_and_never_removes(store, tmp_path):
    lines = []
    path = _file(tmp_path, [{"card": "hf_chronos_2", "valid_from": "2026-01-01", "valid_to": None},
                            {"card": "kaggle_llama_3_2", "valid_from": "2026-09-01", "valid_to": None},
                            {"card": "missing", "valid_from": "2026-01-01", "valid_to": None}])
    assert systems.load_system_file(store, path, lines.append) == {"added": 2, "updated": 0, "unchanged": 0, "failed": 1}
    assert any("created system 'Northwind Forecasting'" in x for x in lines) and any("FAILED" in x for x in lines)
    assert systems.load_system_file(store, path, lines.append) == {"added": 0, "updated": 0, "unchanged": 2, "failed": 1}

    path = _file(tmp_path, [{"card": "hf_chronos_2", "valid_from": "2026-01-01", "valid_to": "2026-09-01"}])
    assert systems.load_system_file(store, path, lines.append) == {"added": 0, "updated": 1, "unchanged": 0, "failed": 0}
    sid = store.list_systems()[0]["system_id"]
    assert [(l["card_id"], l["valid_to"]) for l in store.system_links(sid)] == [
        ("hf_chronos_2", "2026-09-01T00:00:00+00:00"), ("kaggle_llama_3_2", None)]   # the link left out of the file stays


def test_system_files_folder(store, tmp_path):
    (tmp_path / "bad.json").write_text("{not json")
    _file(tmp_path, [{"card": "hf_chronos_2", "valid_from": "2026-09-01", "valid_to": None}], "a.json")
    lines = []
    assert systems.load_system_files(store, tmp_path, lines.append) == {"added": 1, "updated": 0, "unchanged": 0, "failed": 1}
    assert systems.load_system_files(store, tmp_path / "missing", lines.append)["added"] == 0

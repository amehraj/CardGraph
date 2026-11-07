"""Bulk loading from corpus/<type>/<card_id>/<label>.md|.txt (in-memory store, stubbed model)."""
import os

import pytest

from cardgraph import load_corpus

from .fakes import FakeStore, stub_models


def write(corpus, rel, text, mtime):
    path = corpus / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    os.utime(path, (mtime, mtime))
    return path


@pytest.fixture
def corpus(tmp_path):
    c = tmp_path / "corpus"
    write(c, "ai_model/m1/3.7.txt", "Model one, later text.", 2000)
    write(c, "ai_model/m1/3.5.txt", "Model one.", 1000)                  # older file, loaded first
    write(c, "data/d1/2024.md", "**Dataset one**", 1000)
    write(c, "software_user/u1/v1.txt", "User one.", 1000)
    write(c, "raw/ignored.md", "not loaded", 1000)
    write(c, "ai_model/m1/notes.json", "{}", 1000)                       # not a card file
    return c


def test_scan_reads_the_layout_oldest_first(corpus):
    found = load_corpus.scan(corpus)
    assert set(found) == {("AI_Model", "m1"), ("Data", "d1"), ("Software_User", "u1")}
    assert [p.name for p in found[("AI_Model", "m1")]] == ["3.5.txt", "3.7.txt"]


def test_load_adds_data_first_then_models_and_cleans_markdown(corpus, monkeypatch):
    stub_models(monkeypatch)
    store, lines = FakeStore(), []
    counts = load_corpus.load(store, corpus, k=1, out=lines.append)
    assert counts == {"added": 4, "skipped": 0, "warned": 0, "failed": 0}
    assert [(w.card_id, w.version_label) for w in store.writes] == [("d1", "2024"), ("m1", "3.5"), ("m1", "3.7"), ("u1", "v1")]
    assert store.writes[0].raw_text == "Dataset one" and store.writes[0].source == "corpus/data/d1/2024.md"
    assert store.writes[2].close_version_id == "ai_model_m1@3.5"


def test_rerun_skips_unchanged_and_never_rewrites_a_changed_file(corpus, monkeypatch):
    stub_models(monkeypatch)
    store = FakeStore()
    load_corpus.load(store, corpus, k=1, out=lambda _: None)
    write(corpus, "ai_model/m1/3.5.txt", "Model one, edited in place.", 3000)
    lines = []
    counts = load_corpus.load(store, corpus, k=1, out=lines.append)
    assert counts == {"added": 0, "skipped": 3, "warned": 1, "failed": 0}
    assert any("m1@3.5: WARNING" in line for line in lines) and len(store.writes) == 4


def test_only_one_card(corpus, monkeypatch):
    stub_models(monkeypatch)
    store = FakeStore()
    load_corpus.load(store, corpus, only_card="u1", k=1, out=lambda _: None)
    assert [w.card_id for w in store.writes] == ["u1"]
    with pytest.raises(SystemExit):
        load_corpus.load(store, corpus, only_card="missing", out=lambda _: None)


def test_a_failed_card_is_reported_and_the_rest_continue(corpus, monkeypatch):
    stub_models(monkeypatch)
    real = load_corpus.add_version

    def flaky(store, label, card_id, *a, **k):
        if card_id == "d1":
            raise load_corpus.CardError("model call failed")
        return real(store, label, card_id, *a, **k)
    monkeypatch.setattr(load_corpus, "add_version", flaky)
    lines = []
    counts = load_corpus.load(FakeStore(), corpus, k=1, out=lines.append)
    assert counts["failed"] == 1 and counts["added"] == 3 and any("d1@2024: FAILED" in x for x in lines)

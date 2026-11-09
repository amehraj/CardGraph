"""Bulk loading from corpus/<type>/<card_id>.md|.txt (in-memory store, stubbed model)."""
import pytest

from cardgraph import load_corpus

from .fakes import FakeStore, stub_models


def write(corpus, rel, text):
    path = corpus / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def corpus(tmp_path):
    c = tmp_path / "corpus"
    write(c, "ai_model/m1.txt", "Model one.")
    write(c, "data/d1.md", "**Dataset one**")
    write(c, "software_user/u1.txt", "User one.")
    write(c, "raw/ignored.md", "not loaded")
    write(c, "ai_model/notes.json", "{}")                                # not a card file
    return c


def test_scan_reads_the_layout_in_load_order(corpus):
    assert [(label, card_id) for label, card_id, _ in load_corpus.scan(corpus)] == [
        ("Data", "d1"), ("AI_Model", "m1"), ("Software_User", "u1")]


def test_load_adds_data_first_then_models_and_cleans_markdown(corpus, monkeypatch):
    stub_models(monkeypatch)
    store, lines = FakeStore(), []
    counts = load_corpus.load(store, corpus, k=1, out=lines.append)
    assert counts == {"added": 3, "skipped": 0, "warned": 0, "failed": 0}
    assert [w.card_id for w in store.writes] == ["d1", "m1", "u1"]
    assert store.writes[0].raw_text == "Dataset one" and store.writes[0].source == "corpus/data/d1.md"


def test_rerun_skips_unchanged_and_never_replaces_a_card(corpus, monkeypatch):
    stub_models(monkeypatch)
    store = FakeStore()
    load_corpus.load(store, corpus, k=1, out=lambda _: None)
    write(corpus, "ai_model/m1.txt", "Model one, edited.")
    write(corpus, "data/u1.txt", "Same id as the user card.")            # same id under another type
    lines = []
    counts = load_corpus.load(store, corpus, k=1, out=lines.append)
    assert counts == {"added": 0, "skipped": 2, "warned": 2, "failed": 0}
    assert any("ai_model/m1.txt: WARNING a card with id 'm1' already exists" in line for line in lines)
    assert len(store.writes) == 3 and store.cards["m1"]["raw_text"] == "Model one."


def test_only_one_card(corpus, monkeypatch):
    stub_models(monkeypatch)
    store = FakeStore()
    load_corpus.load(store, corpus, only_card="u1", k=1, out=lambda _: None)
    assert [w.card_id for w in store.writes] == ["u1"]
    with pytest.raises(SystemExit):
        load_corpus.load(store, corpus, only_card="missing", out=lambda _: None)


def test_a_failed_card_is_reported_and_the_rest_continue(corpus, monkeypatch):
    stub_models(monkeypatch)
    real = load_corpus.add_card

    def flaky(store, label, card_id, *a, **k):
        if card_id == "d1":
            raise load_corpus.CardError("model call failed")
        return real(store, label, card_id, *a, **k)
    monkeypatch.setattr(load_corpus, "add_card", flaky)
    lines = []
    counts = load_corpus.load(FakeStore(), corpus, k=1, out=lines.append)
    assert counts["failed"] == 1 and counts["added"] == 2 and any("data/d1.md: FAILED" in x for x in lines)

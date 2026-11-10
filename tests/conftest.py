"""Tests run against a fixed test vocabulary (tests/vocabularies_test.json), not the project's
vocabularies.json, so matching, synonyms and choices are tested whatever the project file holds."""
import json
from pathlib import Path

import pytest

from cardgraph import vocabulary

_TEST_VOCABULARIES = json.loads((Path(__file__).parent / "vocabularies_test.json").read_text(encoding="utf-8"))["vocabularies"]


@pytest.fixture(autouse=True)
def test_vocabulary(monkeypatch, tmp_path):
    """Test reference values, and an empty learned file in a temporary folder (never the project's)."""
    monkeypatch.setattr(vocabulary, "VOCABULARIES", _TEST_VOCABULARIES)
    monkeypatch.setattr(vocabulary, "LEARNED_PATH", tmp_path / "learned_vocabularies.json")
    monkeypatch.setattr(vocabulary, "LEARNED", {})

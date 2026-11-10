"""Settings: backend dispatch, and the empty-API-key fallback (a blank LOCAL_MODEL_API_KEY= line
once broke every local call, because the openai SDK rejects an empty key)."""
import importlib

import pytest

import cardgraph.config as config_module
import cardgraph.extraction.llm_client as llm_client_module


@pytest.fixture(autouse=True)
def restore():
    yield
    importlib.reload(config_module)
    importlib.reload(llm_client_module)


@pytest.mark.parametrize("value, expected", [(None, "local"), ("", "local"), ("sk-real-key-123", "sk-real-key-123")])
def test_local_api_key_fallback(monkeypatch, value, expected):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)  # the real .env must not decide the result
    if value is None:
        monkeypatch.delenv("LOCAL_MODEL_API_KEY", raising=False)
    else:
        monkeypatch.setenv("LOCAL_MODEL_API_KEY", value)
    assert importlib.reload(config_module).LOCAL_MODEL_API_KEY == expected


@pytest.mark.parametrize("backend, module", [("claude", "claude_client"), ("local", "local_client")])
def test_backend_dispatch(monkeypatch, backend, module):
    monkeypatch.setenv("LLM_BACKEND", backend)
    importlib.reload(config_module)
    assert importlib.reload(llm_client_module).extract_structured.__module__ == f"cardgraph.extraction.{module}"

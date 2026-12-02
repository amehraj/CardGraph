"""Extraction with a stubbed model call: quote checks (C2), reference matching, malformed and degenerate output."""
import pytest

from cardgraph.extraction import component_user, extractor
from cardgraph.extraction.extractor import ExtractionCallFailed, as_item, resolve_items
from cardgraph.text import normalize_text


def test_as_item_treats_anything_but_a_dict_as_empty():
    assert as_item({"value": "High", "quote": "high"}) == {"value": "High", "quote": "high"}
    assert as_item("Medical Diagnosis") == {} and as_item(None) == {}


def test_malformed_item_is_dropped_as_unsupported_not_crashing():
    # seen live: llama3.1-8b returned a bare string inside a list
    doc = normalize_text("The model is intended for medical diagnosis.", "doc1")
    unsupported = []
    values, spans = resolve_items(doc, "intended_use.use_types", "Use_Type",
                                  [{"value": "medical diagnosis", "quote": "medical diagnosis"}, "Medical Diagnosis"], unsupported)
    assert values == ["Medical Diagnosis"] and len(spans) == 1   # matched to the reference spelling
    assert len(unsupported) == 1 and unsupported[0].claimed_quote == ""


def test_degenerate_oversized_list_is_a_failed_call():
    doc = normalize_text("The model is intended for medical diagnosis.", "doc1")
    with pytest.raises(ExtractionCallFailed):
        resolve_items(doc, "intended_use.use_types", "Use_Type", [{"value": "x", "quote": "medical"}] * 200, [])


CARD = ("Chronos-2 is a time series foundation model for zero-shot forecasting.\n"
        "The overall risk is assessed as high. Do not use it for medical decisions.")


def _stub_sections(monkeypatch, answers):
    def fake(system, user, schema, tool_name="emit_extraction", **kw):
        for section, answer in answers.items():
            if f"Task: {extractor.prompts._SECTION_INSTRUCTIONS[section]}" in user:
                return answer
        return {}
    monkeypatch.setattr(extractor, "extract_structured", fake)


def test_card_extraction_keeps_quoted_values_and_drops_invented_ones(monkeypatch):
    _stub_sections(monkeypatch, {
        "intended_use": {"use_types": [{"value": "Time series forecasting", "quote": "zero-shot forecasting"},
                                       {"value": "Trading", "quote": "used for trading"}], "domains": [], "user_types": []},
        "misuse": {"use_types": [], "domains": [], "user_types": []},
        "bias": {"bias_types": [], "mitigation_types": []},
        "risk": {"severity": {"value": "high", "quote": "assessed as high"}, "factors": [], "mitigation_types": []},
    })
    r = extractor.extract_card_from_text(CARD, "AI_Model", "hf_chronos_2@1")
    assert r.values["intended_use"]["use_types"] == ["Time series forecasting"]
    assert r.values["risk"]["severity"] == "High"
    assert [u.claimed_value for u in r.unsupported_items] == ["Trading"]
    assert r.provenance["intended_use"].status == "DOCUMENTED" and r.provenance["bias"].status == "NOT_DOCUMENTED"
    assert {(c.field_path, c.value) for c in r.claims} == {("intended_use.use_types", "Time series forecasting"), ("risk.severity", "High")}


def test_a_failed_section_is_recorded_and_left_empty(monkeypatch):
    def fake(system, user, schema, **kw):
        if "MISUSE" in user:
            raise RuntimeError("no tool call")
        return {"use_types": [], "domains": [], "user_types": [], "bias_types": [], "mitigation_types": [],
                "severity": {"value": "", "quote": ""}, "factors": []}
    monkeypatch.setattr(extractor, "extract_structured", fake)
    r = extractor.extract_card_from_text(CARD, "Data", "d@1")
    assert r.failed_sections == {"misuse": "no tool call"} and r.values["misuse"] == {"use_types": [], "domains": [], "user_types": []}


COMPONENT = ("Function\nThis component's function is to use ai model.\nAccess\nIt is accessible to users with the analyst role.\n"
             "Data Access\nThe component reads from the Chronos datasets.")


def test_component_extraction_offers_reference_and_graph_values(monkeypatch):
    seen = {}

    def fake(system, user, schema, **kw):
        seen["roles"] = schema["properties"]["access_roles"]["description"]
        return {"functions": [{"value": "use_model", "quote": "use ai model"}],
                "access_roles": [{"value": "Analyst", "quote": "the analyst role"}],
                "accesses": [{"reference": "the Chronos datasets", "element_type": "Data", "quote": "the Chronos datasets"},
                             {"reference": "Some model", "element_type": "AI_Model", "quote": "not in the text"}]}
    monkeypatch.setattr(component_user, "extract_structured", fake)
    r = component_user.extract_component_from_text(COMPONENT, "c@1", {"Software_User_Role_Type": ["Analyst"]})
    assert "Analyst" in seen["roles"] and "Doctor" in seen["roles"]     # graph value + reference value
    assert r.values == {"functions": ["Use AI Model"], "access_roles": ["Analyst"],
                        "accesses": [{"reference": "the Chronos datasets", "element_type": "Data"}]}
    assert [u.field_path for u in r.unsupported_items] == ["accesses"]
    assert r.provenance["accesses"].spans[0].quote == "the Chronos datasets"


@pytest.mark.parametrize("answer, expected, unsupported", [
    ({"value": "", "quote": "Analyst 1 reports to Analyst 2."}, None, 0),             # quote without value
    ({"value": "Analyst 2", "quote": "not in the source"}, None, 1),                   # value without a real quote
    ({"value": "Analyst 2", "quote": "Analyst 1 reports to Analyst 2."}, "Analyst 2", 0),
])
def test_assigned_user_needs_both_value_and_quote(monkeypatch, answer, expected, unsupported):
    monkeypatch.setattr(component_user, "extract_structured", lambda *a, **k: {"roles": [], "assigned_user": answer})
    r = component_user.extract_user_from_text("Analyst 1 reports to Analyst 2.", "u@1", {})
    assert r.values["assigned_user"] == expected and len(r.unsupported_items) == unsupported
    assert r.provenance["assigned_user"].status == ("DOCUMENTED" if expected else "NOT_DOCUMENTED")


def test_identity_tolerates_missing_fields(monkeypatch):
    monkeypatch.setattr(extractor, "extract_structured",
                        lambda *a, **k: {"element_name": {"value": " Chronos-2 ", "quote": "Chronos-2"}, "organization_name": "Amazon"})
    assert extractor.extract_identity("Chronos-2 card") == ({"element_name": "Chronos-2", "core_name": "", "organization_name": ""}, [])


def test_identity_value_without_a_quote_in_the_text_is_dropped(monkeypatch):
    monkeypatch.setattr(extractor, "extract_structured", lambda *a, **k: {
        "element_name": {"value": "Chronos-2", "quote": "Chronos-2"},
        "core_name": {"value": "Chronos", "quote": ""},
        "organization_name": {"value": "Amazon", "quote": "Developed by Amazon"}})
    identity, unsupported = extractor.extract_identity("Chronos-2 is a forecasting model.")
    assert identity == {"element_name": "Chronos-2", "core_name": "", "organization_name": ""}
    assert [(u.field_path, u.claimed_value) for u in unsupported] == [("identity.core_name", "Chronos"),
                                                                       ("identity.organization_name", "Amazon")]


def test_prompts_ask_for_one_concept_per_list_item():
    from cardgraph.extraction import prompts
    assert "each item names exactly one concept" in prompts.SYSTEM_PROMPT
    assert "'X testing' and 'Y testing'" in prompts.SYSTEM_PROMPT
    item = prompts.section_tool_schema("intended_use")["properties"]["use_types"]["items"]["properties"]["value"]
    assert "one concept" in item["description"]


def test_a_list_value_becomes_one_item_per_string_and_other_types_count_as_empty(monkeypatch):
    text = "Llama 3.2 is intended for commercial and research use. Risk is moderate."

    def answer(system, prompt, schema, **kwargs):
        if "severity" in schema["properties"]:
            return {"severity": {"value": ["Moderate"], "quote": "Risk is moderate."}, "factors": [], "mitigation_types": []}
        if "use_types" in schema["properties"] and "INTENDED" in prompt:
            return {"use_types": [{"value": ["commercial use", "research use", 7], "quote": "commercial and research use"},
                                  {"value": 3, "quote": "commercial and research use"}], "domains": [], "user_types": []}
        return {}
    monkeypatch.setattr(extractor, "extract_structured", answer)
    r = extractor.extract_card_from_text(text, "AI_Model", "d")
    assert r.values["intended_use"]["use_types"] == ["commercial use", "research use"]
    assert [c.quote for c in r.claims] == ["commercial and research use"] * 2
    assert r.values["risk"]["severity"] is None and r.failed_sections == {}
    assert [u.claimed_value for u in r.unsupported_items] == ["", ""]


def test_use_domain_and_user_fields_are_defined():
    from cardgraph.extraction import prompts
    for section in ("intended_use", "misuse"):
        props = prompts.section_tool_schema(section)["properties"]
        assert "not a licence condition" in props["use_types"]["description"]
        assert "sector or subject area" in props["domains"]["description"]
        assert "not machines" in props["user_types"]["description"]


def test_the_element_name_is_asked_without_a_card_type_descriptor():
    from cardgraph.extraction import prompts
    desc = prompts.identity_tool_schema()["properties"]["element_name"]["properties"]["value"]["description"]
    assert "without a card-type descriptor" in desc and "verbatim, exactly as headed" not in desc


def test_the_rate_limiter_allows_at_most_n_requests_in_any_60_seconds():
    from cardgraph.extraction.local_client import RateLimiter
    now, slept = [0.0], []
    clock = lambda: now[0]                                                # noqa: E731
    def sleep(seconds):
        slept.append(round(seconds, 2))
        now[0] += seconds
    limiter = RateLimiter(15, clock, sleep)
    sent = []
    for _ in range(31):
        limiter.wait()
        sent.append(now[0])
        now[0] += 1.0                                                      # one request per second if allowed
    assert all(sum(1 for t in sent if start <= t < start + 60) <= 15 for start in sent)
    assert slept and slept[0] == 45.05                                     # request 16 waits until request 1 is 60 s old
    RateLimiter(0, clock, lambda s: (_ for _ in ()).throw(AssertionError("must not wait"))).wait()


def test_transient_errors_are_retried_through_the_limiter_and_the_sdk_does_not_retry(monkeypatch):
    import httpx
    import openai
    from cardgraph.extraction import local_client
    built = {}
    monkeypatch.setattr(local_client, "_client", None)
    monkeypatch.setattr(local_client, "OpenAI", lambda **kw: built.update(kw) or object())
    local_client._get_client()
    assert built["max_retries"] == 0
    waits = []
    monkeypatch.setattr(local_client, "_limiter", type("L", (), {"wait": lambda self: waits.append(1)})())
    request = httpx.Request("POST", "https://example.test")
    failures = [openai.RateLimitError("429", response=httpx.Response(429, request=request), body=None)] * 2
    class Client:
        class chat:
            class completions:
                @staticmethod
                def create(**kw):
                    if failures:
                        raise failures.pop()
                    return "ok"
    assert local_client._create(Client, sleep=lambda s: None, model="m") == "ok" and len(waits) == 3


def test_the_servers_retry_after_is_used_and_a_long_one_fails_at_once(monkeypatch):
    import httpx
    import openai
    import pytest
    from cardgraph.extraction import local_client
    monkeypatch.setattr(local_client, "_limiter", type("L", (), {"wait": lambda self: None})())
    request = httpx.Request("POST", "https://example.test")

    def limited(seconds):
        return openai.RateLimitError("429", response=httpx.Response(429, request=request, headers={"retry-after": seconds}), body=None)

    def client(errors):
        class C:
            class chat:
                class completions:
                    @staticmethod
                    def create(**kw):
                        if errors:
                            raise errors.pop(0)
                        return "ok"
        return C
    slept = []
    assert local_client._create(client([limited("7")]), sleep=slept.append, model="m") == "ok" and slept == [7.0]
    calls = [limited("86400")]
    with pytest.raises(openai.RateLimitError):
        local_client._create(client(calls), sleep=slept.append, model="m")
    assert slept == [7.0]                                                     # no waiting for a day


@pytest.mark.parametrize("send, expected", [(True, {"temperature": 0.0}), (False, {})])
def test_temperature_is_sent_only_when_configured(monkeypatch, send, expected):
    from cardgraph import config
    from cardgraph.extraction import local_client
    sent = {}

    class Call:
        function = type("F", (), {"arguments": "{}"})()

    def create(client, **kw):
        sent.update(kw)
        return type("R", (), {"choices": [type("C", (), {"message": type("M", (), {"tool_calls": [Call()]})()})()]})()

    monkeypatch.setattr(config, "LOCAL_MODEL_SEND_TEMPERATURE", send)
    monkeypatch.setattr(local_client, "_get_client", lambda: object())
    monkeypatch.setattr(local_client, "_create", create)
    assert local_client.extract_structured("s", "u", {"type": "object"}) == {}
    assert {k: v for k, v in sent.items() if k == "temperature"} == expected


def test_tool_arguments_out_of_shape_are_repaired_with_the_error_and_otherwise_raise(monkeypatch):
    from cardgraph.extraction import local_client
    schema = {"type": "object", "required": ["factors"], "properties": {"factors": {"type": "array"}}}
    answers = [{"factors": "[{\"value\": \"x\"}], \"other\": []"}, {"factors": [{"value": "x", "quote": "q"}]}]
    errors_seen = []

    def call(system, user, schema_, tool_name, temperature, prior_error):
        errors_seen.append(prior_error)
        return answers.pop(0)

    monkeypatch.setattr(local_client, "_call_tool", call)
    assert local_client.extract_structured("s", "u", schema) == {"factors": [{"value": "x", "quote": "q"}]}
    assert errors_seen[0] is None and "factors" in errors_seen[1]
    monkeypatch.setattr(local_client, "_call_tool", lambda *a: {"factors": "not a list"})
    with pytest.raises(RuntimeError, match="do not match the schema"):
        local_client.extract_structured("s", "u", schema)


def test_tolerated_item_deviations_pass_the_shape_check(monkeypatch):
    from cardgraph.extraction import local_client, prompts
    args = {"severity": {"value": "", "quote": ""}, "factors": [{"value": ["a", "b"]}], "mitigation_types": []}
    monkeypatch.setattr(local_client, "_call_tool", lambda *a: args)
    assert local_client.extract_structured("s", "u", prompts.section_tool_schema("risk")) == args

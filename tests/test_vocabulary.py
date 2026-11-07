"""
Point 6: reference values first (exact/synonym, then similar), then values already in
the graph, else new. The similarity cases are real value pairs from an earlier live
graph: genuine near-duplicates that must merge, and false-positive traps that must not.
"""
from cardgraph import vocabulary as v
from cardgraph.vocabulary import MERGE_THRESHOLD, similarity

# ---- similarity ---------------------------------------------------------------


def test_exact_and_whitespace_variants_score_one():
    assert similarity("Researcher", "Researcher") == 1.0
    assert similarity("Misclassification ", "Misclassification") == 1.0


def test_case_and_plural_variants_merge():
    assert similarity("Researcher", "researchers") >= MERGE_THRESHOLD
    assert similarity("Developer", "developers") >= MERGE_THRESHOLD


def test_punctuation_and_case_variant_merges():
    a = "Usage restrictions limiting the dataset to medical use and monitoring of access under the hospital's authorization process."
    assert similarity(a, a.lower().rstrip(".")) >= MERGE_THRESHOLD


def test_negation_never_merges():
    assert similarity("medical", "non-medical") == 0.0
    assert similarity("medical", "Non-Medical") == 0.0


def test_shared_long_word_does_not_merge_distinct_categories():
    assert similarity("Gender Classification", "Age Classification") < MERGE_THRESHOLD
    assert similarity("Age Classification", "Emotion Classification") < MERGE_THRESHOLD
    assert similarity("Video Analytics Engineer", "ML Engineer") < MERGE_THRESHOLD


def test_similar_spelling_unrelated_words_do_not_merge():
    assert similarity("Exclusion", "Evaluation") < MERGE_THRESHOLD
    assert similarity("Automation", "Confirmation") < MERGE_THRESHOLD


def test_short_term_and_its_sentence_elaboration_merge():
    assert similarity("Human-in-the-loop controls", "human-in-the-loop controls requiring doctor confirmation") >= MERGE_THRESHOLD
    assert similarity("Human-in-the-loop controls",
                      "human-in-the-loop controls, requiring a doctor to confirm any alert") >= MERGE_THRESHOLD
    assert similarity("Usage restrictions", "Usage restrictions and monitoring") >= MERGE_THRESHOLD


def test_one_generic_word_does_not_swallow_a_phrase():
    assert similarity("Monitoring", "Usage restrictions and monitoring of access") < MERGE_THRESHOLD


# ---- matching order -------------------------------------------------------------


def test_reference_exact_and_synonym():
    assert v.match_reference("Severity", "high") == ("High", True)
    assert v.match_reference("Severity", "severe") == ("High", True)          # synonym
    assert v.match_reference("Mitigation_Type", "encryption") == ("Security hardening", True)


def test_reference_similarity_is_step_two():
    assert v.match_reference("User_Type", "researchers") == ("Researcher", True)
    assert v.match_reference("Use_Type", "Time series forecasting") == ("Time series forecasting", False)


def test_reference_wins_over_a_graph_value():
    # "researchers" is close to both; the reference value is checked first
    assert v.match_known("User_Type", "researchers", ["Researchers group"]) == "Researcher"


def test_graph_value_is_step_three_then_new():
    assert v.match_known("Use_Type", "time series forecasting", ["Time series forecasting"]) == "Time series forecasting"
    assert v.match_known("Use_Type", "Weather nowcasting", ["Time series forecasting"]) == "Weather nowcasting"


def test_best_match_is_deterministic_and_thresholded():
    assert v.best_match("analysts", ["Analyst", "Analysis"]) == "Analyst"
    assert v.best_match("forecasting", ["Advertising"]) is None


# ---- card values and schemas ----------------------------------------------------


def test_vocab_items_and_map_values_cover_lists_and_severity():
    values = {"intended_use": {"use_types": ["a", "b"], "domains": [], "user_types": []},
              "misuse": {"use_types": [], "domains": [], "user_types": []},
              "bias": {"bias_types": [], "mitigation_types": []},
              "risk": {"severity": "high", "factors": [], "mitigation_types": []}}
    assert ("risk.severity", "Severity", "high") in v.vocab_items(values, "AI_Model")
    v.map_values(values, "AI_Model", lambda path, vocab, x: "same" if vocab == "Use_Type" else x.upper())
    assert values["intended_use"]["use_types"] == ["same"]  # duplicates produced by the mapping are dropped
    assert values["risk"]["severity"] == "HIGH"


def test_closed_vocabulary_enum_is_reference_plus_graph_values():
    schema = v.load_card_schema("AI_Model", {"Severity": ["Very Low"]})
    enum = schema["properties"]["risk"]["properties"]["severity"]["anyOf"][0]["enum"]
    assert "High" in enum and "Very Low" in enum
    open_field = schema["properties"]["intended_use"]["properties"]["use_types"]["items"]
    assert open_field == {"type": "string"}
